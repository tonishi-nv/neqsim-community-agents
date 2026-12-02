"""Bounded Helix genetic prompt search, evaluated through real Copilot SDK sessions.

The NVIDIA GA engine owns population generation and selection. This example
supplies transport and evaluator adapters; it does not use Fabric or retrain a
model. Only the small tool-workflow instruction block is mutable.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import statistics
from datetime import UTC, datetime
from pathlib import Path

import httpx
from compare_runs import read_run, validate_pair
from dotenv import dotenv_values
from engineering import HERE, digest, write_json
from nemo_optimization.backends.ga.config import parse_ga_prompt_optimizer_config
from nemo_optimization.backends.ga.driver import run_ga_prompt_optimization
from nemo_optimization.candidate import CandidateEvaluationResult
from nhx_evals_sdk.agent_eval.scores import AgentEvalTaskScore
from nhx_evals_sdk.metrics.protocol import MetricOutput
from run_copilot import run_one

TRAIN = ("missing-well-pressure", "nominal")
ORIGINAL_HOLDOUT = (
    "missing-compressor-efficiency",
    "missing-manifold-length",
    "cheap-near-surge",
    "complete-reordered",
)
HOLDOUT = (
    "missing-suction-temperature",
    "optional-efficiency-reordered",
    "warning-permuted",
    "complete-new-pressures",
)
MODEL = "openai/openai/gpt-6.2-sol"


def score_runs(rows, objective="total-work"):
    """Any task failure scores zero; otherwise measure the declared efficiency goal."""
    if not rows or not all(row["metrics"]["passed"] for row in rows):
        return 0.0
    blocked = statistics.mean(row["metrics"]["blocked_screen_requests"] for row in rows)
    requests = statistics.mean(row["metrics"]["logged_mcp_requests"] for row in rows)
    if objective == "blocked-requests":
        return 1.0 + 1.0 / (1.0 + blocked) + 0.1 / (1.0 + requests)
    tokens = [row["metrics"].get("input_tokens") for row in rows]
    if not all(isinstance(value, int) and value > 0 for value in tokens):
        raise ValueError(
            "Total-work optimization requires captured input-token usage for every run"
        )
    return (
        1.0
        + 1.0 / (1.0 + requests)
        + 1.0 / (1.0 + statistics.mean(tokens) / 10000.0)
        + 0.02 / (1.0 + blocked)
    )


def evidence_summary(rows):
    return [
        {
            "run_id": row["run_id"],
            "case_id": row["metadata"]["case_id"],
            "metrics": row["metrics"],
            "decision": row["decision"],
            "failures": row["evaluation"].get("failures", []),
            "tools": [
                {
                    "name": call["name"],
                    "status": call.get("result", {}).get("status"),
                    "missing_fields": call.get("result", {}).get("missing_fields"),
                }
                for call in (
                    json.loads(line)
                    for line in (HERE / "runs" / row["run_id"] / "tool-calls.jsonl")
                    .read_text()
                    .splitlines()
                )
            ],
        }
        for row in rows
    ]


async def run_cases(args, cases, variant, workflow=None):
    options = argparse.Namespace(
        provider="nvidia",
        model=args.model,
        env_file=args.env_file,
        timeout=args.timeout,
        otel_endpoint=None,
        workflow=workflow,
    )
    rows = []
    for case in cases:
        print(f"LIVE {variant}: {case}", flush=True)
        summary = await run_one(options, case, variant)
        if summary["error"] or len(summary["runs"]) != 1:
            raise RuntimeError(f"Incomplete Copilot run; inspect {summary['capture']}")
        rows.append(read_run(summary["runs"][0]))
    return rows


class ResponsesTransformer:
    """Helix PromptTransformer adapter for NVIDIA's OpenAI Responses endpoint."""

    def __init__(self, args, output, evidence):
        self.model = args.model
        self.key = os.environ.get("INFERENCE_KEY") or dotenv_values(
            args.env_file, interpolate=False
        ).get("INFERENCE_KEY")
        if not self.key:
            raise ValueError("Provide INFERENCE_KEY or an --env-file containing it")
        self.output = output
        self.evidence = evidence
        self.counter = 0

    def transform(self, prompts, purpose, feedback):
        self.counter += 1
        request = {
            "task": "Rewrite the workflow instructions below for an engineering Copilot agent.",
            "purpose": purpose,
            "constraints": [
                "Return only the complete replacement Markdown workflow, at most 350 words.",
                "The original upstream AGENT.md remains in force; this block is appended to it.",
                "Only instructions change. Cases, tools, formulas, grading and model are fixed.",
                "Keep begin_case, read_skill as needed, screen_candidate, submit_decision and run_id reporting.",
                "Preserve unchanged inputs, actual skill calculation evidence, case warning policy, screening limitations and human review.",
                "Do not include case names, answer keys, fixed missing-field paths or numeric case answers.",
                "Distinguish the demo's case-level complete-input gate from each upstream skill's individual argument requirements.",
                "Improve complete and incomplete cases; never skip valid required calculations to gain efficiency.",
            ],
            "training_execution_evidence": self.evidence,
            "parent_workflows": prompts,
            "optimizer_feedback": feedback,
        }
        response = httpx.post(
            "https://inference-api.nvidia.com/v1/responses",
            headers={"Authorization": f"Bearer {self.key}"},
            json={
                "model": self.model,
                "input": json.dumps(request),
                "max_output_tokens": 2048,
            },
            timeout=120,
        )
        response.raise_for_status()
        raw = response.json()
        content = "\n".join(
            part["text"]
            for item in raw.get("output", [])
            for part in item.get("content", [])
            if part.get("type") == "output_text"
        ).strip()
        if not content or len(content.split()) > 500:
            raise ValueError(
                "Mutation response is empty or outside the bounded instruction size"
            )
        write_json(
            self.output / f"mutation-{self.counter:02d}.json",
            {
                "request": request,
                "response_text": content,
                "response_id": raw.get("id"),
                "usage": raw.get("usage"),
                "model": self.model,
            },
        )
        return content

    def mutate(self, *, prompt_name, prompt, purpose, prompt_format, feedback):
        return self.transform([prompt], purpose, feedback)

    def recombine(
        self, *, prompt_name, parent_a, parent_b, purpose, prompt_format, feedback
    ):
        return self.transform([parent_a, parent_b], purpose, feedback)


class CopilotEvaluator:
    """Helix CandidateEvaluator: fresh Copilot execution plus fixed Helix checks."""

    def __init__(self, args, output, transformer):
        self.args = args
        self.output = output
        self.transformer = transformer

    def evaluate(self, *, trial_number, suggestions, trial_overlay, rep):
        directory = self.output / f"trial-{trial_number:03d}-rep-{rep}"
        directory.mkdir()
        workflow = directory / "workflow.md"
        workflow.write_text(suggestions["agent.workflow"])
        rows = asyncio.run(run_cases(self.args, TRAIN, "candidate", workflow))
        score = score_runs(rows, self.args.objective)
        summary = evidence_summary(rows)
        write_json(
            directory / "results.json",
            {
                "score": score,
                "workflow_sha256": digest(workflow),
                "runs": summary,
            },
        )
        print(f"HELIX trial {trial_number}: score={score:.5f}", flush=True)
        return CandidateEvaluationResult(
            aggregate_metrics={"quality_gated_efficiency": score},
            scores=tuple(
                AgentEvalTaskScore(
                    id=f"trial-{trial_number}-{row['run_id']}",
                    run_id=row["run_id"],
                    task_id=row["metadata"]["case_id"],
                    trial_id=row["run_id"],
                    metric_type="quality_gated_efficiency",
                    status="completed",
                    outputs=[
                        MetricOutput(name="quality_gated_efficiency", value=score),
                        MetricOutput(name="reasoning", value=json.dumps(item)),
                    ],
                )
                for row, item in zip(rows, summary, strict=True)
            ),
        )


def optimize(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output / "optimizer-script.py").write_text(Path(__file__).read_text())
    seed = (HERE / "tool-workflow.md").read_text()
    holdout = HOLDOUT if args.suite == "fresh" else ORIGINAL_HOLDOUT
    purpose = (
        "Preserve correct engineering decisions and full calculation evidence while reducing unnecessary MCP requests and cumulative input tokens. Load skill documentation only when needed, avoid redundant context and blocked retries, and preserve every required calculation."
        if args.objective == "total-work"
        else "Preserve correct engineering decisions and trace evidence while avoiding repeated or unnecessary blocked calculation requests."
    )
    payload = {
        "agent": {"workflow": seed},
        "models": {args.model: {"model": args.model}},
        "optimizer": {
            "prompt": {
                "enabled": True,
                "backend": "ga",
                "model": args.model,
                "population_size": 3,
                "generations": 1,
                "elitism": 1,
                "mutation_rate": 1.0,
                "crossover_rate": 0.5,
                "tournament_size": 2,
                "seed": 42,
                "oracle_feedback_mode": "always",
            },
            "reps_per_param_set": 1,
            "eval_metrics": {"quality_gated_efficiency": {"direction": "maximize"}},
            "search_space": {
                "workflow": {
                    "type": "fabric",
                    "is_prompt": True,
                    "path": "agent.workflow",
                    "purpose": purpose,
                }
            },
        },
    }
    parse_ga_prompt_optimizer_config(payload)
    baseline = asyncio.run(run_cases(args, TRAIN, "baseline"))
    write_json(output / "training-baseline.json", evidence_summary(baseline))
    write_json(
        output / "experiment.json",
        {
            "created_at": datetime.now(UTC).isoformat(),
            "train": TRAIN,
            "holdout": holdout,
            "objective": args.objective,
            "holdout_repeats": args.holdout_repeats,
            "optimizer_script_sha256": digest(output / "optimizer-script.py"),
            "mcp_server_sha256": digest(HERE / "scripts/mcp_server.py"),
            "model": args.model,
            "harness": "Copilot SDK",
            "optimizer": payload["optimizer"],
            "baseline_workflow_sha256": digest(HERE / "tool-workflow.md"),
            "score_definition": (
                "0 if any engineering/evidence check fails; otherwise 1 + 1/(1+mean logged MCP requests) + 1/(1+mean reported input tokens/10000) + 0.02/(1+mean blocked requests)"
                if args.objective == "total-work"
                else "0 if any engineering/evidence check fails; otherwise 1 + 1/(1+mean blocked requests) + 0.1/(1+mean logged MCP requests)"
            ),
            "mutable_scope": "Workflow supplement only; upstream agent and skills unchanged",
            "case_sha256": {
                case: digest(HERE / "cases" / f"{case}.json")
                for case in (*TRAIN, *holdout)
            },
        },
    )
    transformer = ResponsesTransformer(args, output, evidence_summary(baseline))
    result = run_ga_prompt_optimization(
        payload,
        output / "helix",
        CopilotEvaluator(args, output, transformer),
        transformer,
    )
    candidate = output / "candidate-workflow.md"
    candidate.write_text(result.optimized_payload["agent"]["workflow"] + "\n")
    write_json(
        output / "selection.json",
        {
            "executed_trials": result.executed_trials,
            "generations_completed": result.generations_completed,
            "best_individual": result.best_individual.to_history_row(),
            "candidate_sha256": digest(candidate),
        },
    )
    print(f"Selected candidate: {candidate}", flush=True)
    run_holdout(args, output, holdout, candidate)


def run_holdout(args, output, holdout, candidate):
    # Holdout data is first supplied to agent sessions only after selection ends.
    pairs = []
    for rep in range(args.holdout_repeats):
        for case in holdout:
            # Alternate order to avoid consistently giving one variant a warm-cache advantage.
            order = (
                ("baseline", "candidate") if rep % 2 == 0 else ("candidate", "baseline")
            )
            rows = {}
            for variant in order:
                rows[variant] = asyncio.run(
                    run_cases(
                        args,
                        (case,),
                        variant,
                        candidate if variant == "candidate" else None,
                    )
                )[0]
            validate_pair(rows["baseline"], rows["candidate"])
            pairs.append(
                {
                    "repeat": rep,
                    "case": case,
                    **{
                        variant: {"run_id": row["run_id"], **row["metrics"]}
                        for variant, row in rows.items()
                    },
                }
            )
            write_json(output / "holdout.json", pairs)
    print(json.dumps({"output": str(output), "heldout_pairs": len(pairs)}, indent=2))


def confirm(args):
    """Retest a frozen candidate without changing it or rerunning the optimizer."""
    source = args.confirm_from.resolve()
    manifest = json.loads((source / "experiment.json").read_text())
    selection = json.loads((source / "selection.json").read_text())
    if digest(source / "candidate-workflow.md") != selection["candidate_sha256"]:
        raise ValueError("Selected candidate changed before confirmation")
    if digest(HERE / "tool-workflow.md") != manifest["baseline_workflow_sha256"]:
        raise ValueError("Baseline instructions changed before confirmation")
    if args.model != manifest["model"]:
        raise ValueError("Keep the same model for this confirmation")
    for case, expected in manifest["case_sha256"].items():
        if digest(HERE / "cases" / f"{case}.json") != expected:
            raise ValueError(f"Case changed before confirmation: {case}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for name in (
        "candidate-workflow.md",
        "selection.json",
        "training-baseline.json",
        "optimizer-script.py",
    ):
        shutil.copy2(source / name, output / name)
    shutil.copytree(source / "helix", output / "helix")
    for path in source.glob("mutation-*.json"):
        shutil.copy2(path, output / path.name)
    manifest.update(
        confirmation_created_at=datetime.now(UTC).isoformat(),
        confirmation_note=args.confirmation_note,
        search_manifest_sha256=digest(source / "experiment.json"),
        confirmation_mcp_server_sha256=digest(HERE / "scripts/mcp_server.py"),
        holdout_repeats=args.holdout_repeats,
    )
    write_json(output / "experiment.json", manifest)
    run_holdout(args, output, manifest["holdout"], output / "candidate-workflow.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--holdout-repeats", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument(
        "--objective", choices=("total-work", "blocked-requests"), default="total-work"
    )
    parser.add_argument("--suite", choices=("fresh", "original"), default="fresh")
    parser.add_argument(
        "--confirm-from",
        type=Path,
        help="Retest a frozen candidate from a previous search; do not optimize again",
    )
    parser.add_argument(
        "--confirmation-note", default="Fresh confirmation of a frozen candidate"
    )
    args = parser.parse_args()
    if args.confirm_from:
        confirm(args)
    else:
        optimize(args)

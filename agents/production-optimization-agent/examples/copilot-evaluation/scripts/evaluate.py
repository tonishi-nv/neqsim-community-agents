"""Evaluate actual MCP submissions with NeMo Helix; never supplies answers to the agent."""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from engineering import (
    HERE,
    REGISTRY,
    CommunityBundle,
    digest,
    grade,
    reference,
    write_json,
)
from nhx_evals_sdk.agent_eval.evaluator import AgentEvaluator
from nhx_evals_sdk.agent_eval.tasks import AgentEvalTask
from nhx_evals_sdk.agent_eval.trials import (
    AgentEvalTrial,
    AgentEvalTrialStatus,
    AgentOutput,
    RunnerInfo,
    TrialMeasurements,
)
from nhx_evals_sdk.metrics.protocol import MetricOutput, MetricOutputSpec, MetricResult
from nhx_evals_sdk.values.evidence import (
    CandidateEvidence,
    EvidenceDescriptor,
    parse_atif,
)


def trace_check(case, observed, raw):
    trace = parse_atif(raw)
    calls = [
        c
        for step in trace.steps
        for c in (step.tool_calls or [])
        if c.function_name not in ("read_skill", "begin_case")
    ]
    expected = {skill + "@" + candidate for candidate in observed for skill in REGISTRY}
    names = Counter(c.function_name for c in calls)
    errors = []
    if set(names) != expected:
        errors.append("Relay skill coverage differs from executed candidates")
    observations = {
        r.source_call_id: r
        for step in trace.steps
        if step.observation
        for r in step.observation.results
    }
    for c in calls:
        skill, _, candidate = c.function_name.partition("@")
        if candidate not in observed or skill not in REGISTRY:
            errors.append("Unexpected skill call: " + c.function_name)
            continue
        if c.arguments != case["candidates"][candidate]["skills"][skill]:
            errors.append("Skill arguments differ from fixed case: " + c.function_name)
        result = observations.get(c.tool_call_id)
        if (
            result is None
            or (result.extra or {}).get("tool_result")
            != observed[candidate]["skills"][skill]
        ):
            errors.append(
                "Recorded result does not match scored evidence: " + c.function_name
            )
    return {
        "passed": not errors,
        "failures": errors,
        "skill_calls": len(calls),
        "repeated_skill_calls": sum(max(0, n - 1) for n in names.values()),
        "scope": "engineering tools only, not native Copilot agent-loop coverage",
    }


class EngineeringMetric:
    @property
    def type(self):
        return "engineering"

    def output_spec(self):
        return [
            MetricOutputSpec.continuous_score(x)
            for x in ("workflow_success", "tool_trace_complete", "combined_success")
        ]

    async def compute_scores(self, input):
        case = input.row.data["inputs"]["case"]
        decision = json.loads(input.candidate.output_text or "{}")
        observed = input.candidate.response["observed"]
        scored = grade(
            case, decision, observed, input.row.data["reference"]["expected"]
        )
        handle = await input.candidate.evidence.trace(format="atif")
        traced = trace_check(case, observed, await handle.trace())
        return MetricResult(
            outputs=[
                MetricOutput(name=n, value=float(v))
                for n, v in (
                    ("workflow_success", scored["passed"]),
                    ("tool_trace_complete", traced["passed"]),
                    ("combined_success", scored["passed"] and traced["passed"]),
                )
            ]
        )


class SubmissionRunner:
    def __init__(self, directory):
        self.directory = directory

    def runner_info(self):
        return RunnerInfo(
            name="copilot-mcp-submission-replay",
            version="1",
            config={
                "execution": "offline evaluation of actual tool submissions",
                "run_id": self.directory.name,
            },
        )

    async def run_tasks(self, tasks, config=None):
        d = self.directory
        meta = json.loads((d / "metadata.json").read_text())
        return [
            AgentEvalTrial(
                id=t.id,
                task_id=t.id,
                status=AgentEvalTrialStatus.COMPLETED,
                output=AgentOutput(
                    output_text=(d / "decision.json").read_text(),
                    response={
                        "observed": json.loads((d / "observed.json").read_text())
                    },
                ),
                evidence=CandidateEvidence(
                    descriptors={
                        "trace": EvidenceDescriptor(
                            kind="trace",
                            format="atif",
                            data=json.loads((d / "tool-trace.atif.json").read_text()),
                            description="ATIF derived from actual Relay tool events; raw export preserved",
                        )
                    }
                ),
                measurements=TrialMeasurements(runtime_sec=meta.get("elapsed_s")),
                metadata={"surface": meta["surface"], "trace_scope": "tool boundary"},
            )
            for t in tasks
        ]


async def evaluate(directory):
    directory = Path(directory).resolve()
    meta = json.loads((directory / "metadata.json").read_text())
    if meta.get("instrumentation") == "none":
        raise ValueError(
            "This is the no-NVIDIA baseline. Rerun the unchanged baseline with production-optimization-observed, then evaluate that recorded run."
        )
    case = json.loads((directory / "case.json").read_text())
    decision = json.loads((directory / "decision.json").read_text())
    observed = json.loads((directory / "observed.json").read_text())
    bundle = CommunityBundle()
    meta = json.loads((directory / "metadata.json").read_text())
    if bundle.provenance()["source_sha256"] != meta["provenance"]["source_sha256"]:
        raise ValueError(
            "Installed source changed since execution; refusing to recompute a different reference"
        )
    expected = reference(case, bundle)
    score = grade(case, decision, observed, expected)
    trace = trace_check(
        case, observed, json.loads((directory / "tool-trace.atif.json").read_text())
    )
    task = AgentEvalTask(
        id=case["id"],
        intent=case["objective"],
        inputs={"case": case},
        reference={"expected": expected},
        metrics=[EngineeringMetric()],
    )
    result = await AgentEvaluator().run(
        tasks=[task], target=SubmissionRunner(directory)
    )
    if (directory / "evaluation.json").exists():
        history = (
            directory
            / "evaluation-history"
            / datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
        )
        history.mkdir(parents=True)
        shutil.copy2(directory / "evaluation.json", history / "evaluation.json")
        if (directory / "helix").exists():
            shutil.move(str(directory / "helix"), history / "helix")
    result.persist(directory / "helix")
    summary = {
        "run_id": directory.name,
        "case_id": case["id"],
        "variant": meta["variant"],
        "workflow": score,
        "tool_trace": trace,
        "helix_metric_errors": result.summary.error_count,
        "passed": score["passed"]
        and trace["passed"]
        and result.summary.error_count == 0,
        "metrics": {
            s.name: {"mean": s.mean, "count": s.count}
            for s in result.summary.scores.scores
        },
        "grader_sha256": digest(HERE / "scripts/engineering.py"),
        "path_rule": "Numeric array index notation accepts both wells.0 and wells[0]; other path components must match.",
        "limits": "Structured decision checks; does not comprehensively grade free-text claims or prove physical plant validity.",
    }
    write_json(directory / "evaluation.json", summary)
    write_json(directory / "reference.json", expected)
    from observability import build_report

    build_report(directory)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", help="Run directory, run ID, or latest")
    a = p.parse_args()
    if a.run == "latest":
        completed = sorted(
            (HERE / "runs").glob("*/decision.json"), key=lambda x: x.stat().st_mtime
        )
        if not completed:
            raise SystemExit("No submitted MCP run yet")
        directory = completed[-1].parent
    else:
        directory = Path(a.run)
        if not directory.is_dir():
            directory = HERE / "runs" / a.run
    summary = asyncio.run(evaluate(directory))
    print(json.dumps(summary, indent=2))
    print("Report:", directory.resolve() / "report.html")
    raise SystemExit(0 if summary["passed"] else 1)

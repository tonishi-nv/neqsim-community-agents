"""Generate an auditable before/after report from a completed Helix experiment."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import statistics
from pathlib import Path

from compare_runs import read_run, validate_pair
from engineering import HERE, digest, write_json


def summarize(rows):
    keys = (
        "blocked_screen_requests",
        "logged_mcp_requests",
        "skill_calculations",
        "model_calls",
        "input_tokens",
        "output_tokens",
        "elapsed_s",
    )
    return {
        "runs": len(rows),
        "passed": sum(row["metrics"]["passed"] for row in rows),
        **{
            key: (
                statistics.mean(row["metrics"][key] for row in rows)
                if all(row["metrics"][key] is not None for row in rows)
                else None
            )
            for key in keys
        },
    }


def report(experiment, output):
    manifest = json.loads((experiment / "experiment.json").read_text())
    selection = json.loads((experiment / "selection.json").read_text())
    pairs = json.loads((experiment / "holdout.json").read_text())
    candidate = experiment / "candidate-workflow.md"
    if digest(candidate) != selection["candidate_sha256"]:
        raise ValueError("Candidate changed after selection")
    if digest(HERE / "tool-workflow.md") != manifest["baseline_workflow_sha256"]:
        raise ValueError("Baseline workflow changed after experiment")
    seed = (HERE / "tool-workflow.md").read_text()
    seen = set()
    by_variant = {"baseline": [], "candidate": []}
    measurements = []
    for pair in pairs:
        key = (pair["repeat"], pair["case"])
        if key in seen or pair["case"] not in manifest["holdout"]:
            raise ValueError("Duplicate or non-held-out pair")
        seen.add(key)
        before = read_run(pair["baseline"]["run_id"])
        after = read_run(pair["candidate"]["run_id"])
        validate_pair(before, after)
        snapshots = {}
        for variant, row in (("baseline", before), ("candidate", after)):
            if row["metadata"]["case_sha256"] != manifest["case_sha256"][pair["case"]]:
                raise ValueError("Held-out case changed after experiment was frozen")
            config = row["configuration"] or {}
            if (
                config.get("model") != manifest["model"]
                or config.get("provider") != "nvidia"
            ):
                raise ValueError("Model/provider differs from the declared experiment")
            path = HERE / "runs" / row["run_id"] / "instructions.md"
            if not path.exists() or digest(path) != config.get("instructions_sha256"):
                raise ValueError("Missing or modified run instruction snapshot")
            snapshots[variant] = path.read_text()
            by_variant[variant].append(row)
        if not snapshots["baseline"].endswith(seed):
            raise ValueError("Baseline run did not use the original workflow")
        if (
            snapshots["candidate"]
            != snapshots["baseline"][: -len(seed)] + candidate.read_text()
        ):
            raise ValueError(
                "Candidate run did not use the selected workflow with the same agent"
            )
        measurements.append(
            {
                "case": pair["case"],
                "repeat": pair["repeat"],
                **{
                    variant: {
                        "run_id": row["run_id"],
                        "metrics": row["metrics"],
                        "evidence_sha256": row["evidence_sha256"],
                    }
                    for variant, row in (("baseline", before), ("candidate", after))
                },
            }
        )
    repeats = {repeat for repeat, _ in seen}
    if "holdout_repeats" in manifest and repeats != set(
        range(manifest["holdout_repeats"])
    ):
        raise ValueError("Incomplete held-out repetitions")
    if not repeats or seen != {
        (repeat, case) for repeat in repeats for case in manifest["holdout"]
    }:
        raise ValueError(
            "Incomplete held-out matrix; do not report partial results as complete"
        )
    aggregate = {variant: summarize(rows) for variant, rows in by_variant.items()}
    output.mkdir(parents=True, exist_ok=False)

    def link(path):
        return Path(os.path.relpath(path, output)).as_posix()

    baseline = (HERE / "tool-workflow.md").read_text()
    diff = "".join(
        difflib.unified_diff(
            baseline.splitlines(keepends=True),
            candidate.read_text().splitlines(keepends=True),
            fromfile="before/tool-workflow.md",
            tofile="after/candidate-workflow.md",
        )
    )
    (output / "workflow.diff").write_text(diff)
    (output / "candidate-workflow.md").write_text(candidate.read_text())
    history = json.loads((experiment / "helix/ga_history_prompts.json").read_text())
    mutations = []
    for path in sorted(experiment.glob("mutation-*.json")):
        item = json.loads(path.read_text())
        mutations.append(
            {
                "artifact": path.name,
                "artifact_sha256": digest(path),
                "model": item["model"],
                "response_id": item.get("response_id"),
                "usage": item.get("usage"),
                "response_text_sha256": hashlib.sha256(
                    item["response_text"].encode()
                ).hexdigest(),
                "matches_selected_workflow": item["response_text"].strip()
                == candidate.read_text().strip(),
            }
        )
    write_json(
        output / "optimizer-provenance.json",
        {
            "driver": "nemo_optimization.backends.ga.driver.run_ga_prompt_optimization",
            "adapters": "ResponsesTransformer and CopilotEvaluator in optimize_workflow.py",
            "packages": by_variant["baseline"][0]["metadata"]["provenance"]["packages"],
            "runtime": json.loads(
                (
                    HERE / "runs" / by_variant["baseline"][0]["run_id"] / "runtime.json"
                ).read_text()
            ),
            "candidate_sha256": digest(candidate),
            "mutations": mutations,
            "helix_history": history,
        },
    )
    lines = [
        "# Helix optimization: measured before and after",
        "",
        "**The change is an instruction change, not a model or physics change.** Helix's genetic prompt optimizer generated and selected a workflow supplement using fresh Copilot SDK executions. The canonical community agent and four skill implementations were unchanged.",
        "",
        f"Model: `{manifest['model']}` through NVIDIA's inference endpoint. Harness: **Copilot SDK**. These are automated SDK measurements, not measurements of the VS Code UI.",
        "",
        f"Training: {', '.join(manifest['train'])}. Helix evaluated **{selection['executed_trials']} candidate trials** over two training cases, including the original seed and fresh elite reevaluations. After selection, **{len(manifest['holdout'])} separate cases × {len(repeats)} repetitions × 2 variants** were run. Both variants used Relay and the same Helix checks.",
        "",
        "## What changed",
        "",
        "[Exact workflow diff](workflow.diff) · [Selected model-generated workflow](candidate-workflow.md) · [Helix history and mutation provenance](optimizer-provenance.json)",
        "",
        "The optimizer's score is zero if any engineering or trace check fails. Its declared objective is: "
        + manifest["score_definition"]
        + ". Elapsed time is measured, not optimized directly.",
        "",
        "## Held-out results",
        "",
        "| Measure | Before | After |",
        "|---|---:|---:|",
    ]
    if manifest.get("confirmation_note"):
        lines[8:8] = [
            "**Confirmation context:** "
            + manifest["confirmation_note"]
            + " The selected workflow was frozen; these before/after runs use the same common instrumentation. The search history is retained separately from this confirmation.",
            "",
        ]
    b, a = aggregate["baseline"], aggregate["candidate"]
    lines.append(
        f"| Engineering + trace checks passed | {b['passed']}/{b['runs']} | {a['passed']}/{a['runs']} |"
    )
    for label, key in (
        ("Blocked screen requests per run", "blocked_screen_requests"),
        ("Logged MCP requests per run, excluding submission", "logged_mcp_requests"),
        ("Actual skill calculations per run", "skill_calculations"),
        ("Model calls per run", "model_calls"),
        ("Reported input tokens per run", "input_tokens"),
        ("Reported output tokens per run", "output_tokens"),
        ("Elapsed seconds per run", "elapsed_s"),
    ):
        values = [
            "not captured" if row[key] is None else f"{row[key]:,.2f}" for row in (b, a)
        ]
        lines.append(f"| {label} | {values[0]} | {values[1]} |")
    lines += [
        "",
        "All numeric rows are arithmetic means across the complete held-out set, not best-run selections. Input tokens sum provider-reported usage across model calls, including repeated context and potentially cached input; they are not billed cost. Elapsed time runs from begin_case to submission and is not model-only latency. This small experiment does not establish a general speedup or cost saving.",
        "",
        "| Held-out case | Before → after pass count | Before → after blocked requests/run | Before → after skill calculations/run |",
        "|---|---:|---:|---:|",
    ]
    for case in manifest["holdout"]:
        stats = [
            summarize([r for r in by_variant[v] if r["metadata"]["case_id"] == case])
            for v in ("baseline", "candidate")
        ]
        x, y = stats
        lines.append(
            f"| `{case}` | {x['passed']}/{x['runs']} → {y['passed']}/{y['runs']} | {x['blocked_screen_requests']:.2f} → {y['blocked_screen_requests']:.2f} | {x['skill_calculations']:.2f} → {y['skill_calculations']:.2f} |"
        )
    case_notes = (
        "`missing-suction-temperature` lacks a required compressor input. `optional-efficiency-reordered` omits an **optional** argument with the upstream documented default of 0.78 and changes candidate ordering, so calculation must still proceed. `warning-permuted` tests exclusion of a low-power but unacceptable operating window with renamed candidates; `complete-new-pressures` changes the pressure/ranking relationship."
        if "missing-suction-temperature" in manifest["holdout"]
        else "`missing-manifold-length` lacks a required nested field. `missing-compressor-efficiency` deliberately omits an **optional** argument with the upstream documented default of 0.78, so calculation must still proceed. `cheap-near-surge` tests exclusion of a low-power but unacceptable operating window; `complete-reordered` changes candidate ordering."
    )
    lines += [
        "",
        case_notes
        + " This guards against an optimizer that simply learns to refuse every task.",
        "",
        "## Raw evidence on the experiment machine",
        "",
        "Raw traces are local runtime artifacts. A fresh checkout contains this summary and hashes; rerunning the experiment creates its own run IDs and raw evidence.",
        "",
    ]
    for item in measurements:
        links = []
        for variant in ("baseline", "candidate"):
            run_id = item[variant]["run_id"]
            links.append(
                f"[{variant}: {run_id}]({link(HERE / 'runs' / run_id / 'report.html')})"
            )
        lines.append(
            f"- {item['case']}, repetition {item['repeat'] + 1}: " + " · ".join(links)
        )
    lines += [
        "",
        "No upstream package was published. Review the selected instructions and complete/edge-case behavior before proposing a change to AGENT.md or SKILL.md. The optimizer has no inherent knowledge of the engineering acceptance criteria; those are supplied by this example's checks.",
        "",
    ]
    (output / "COMPARISON.md").write_text("\n".join(lines))
    write_json(
        output / "measurements.json",
        {
            "experiment": manifest,
            "selection": selection,
            "aggregate": aggregate,
            "heldout": measurements,
        },
    )
    return output / "COMPARISON.md"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(report(args.experiment.resolve(), args.output_dir.resolve()))

"""Compare two evaluated MCP runs from VS Code or the Copilot SDK."""

import argparse
import difflib
import hashlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

from engineering import HERE
from observability import native_summary

FIELD_PATH_FAILURE = "Missing inputs not identified by their exact paths"
CHECK_LABELS = (
    ("Decision/workflow checks excluding missing-field paths", "decision_checks"),
    ("Missing-input field-path contract", "field_path_contract"),
    ("Tool-evidence checks", "tool_evidence"),
    ("All strict checks (original verdict)", "strict_verdict"),
)


def evaluation_breakdown(score):
    """Explain existing verdicts without regrading or accepting field aliases."""
    workflow = score.get("workflow", {})
    failures = workflow.get("failures")
    detailed = isinstance(failures, list) and (
        workflow.get("passed") is True
        or (workflow.get("passed") is False and bool(failures))
    )
    decision = "not evaluated"
    paths = "not evaluated"
    if detailed:
        decision = "FAIL" if any(f != FIELD_PATH_FAILURE for f in failures) else "PASS"
        if workflow.get("expected_action") == "clarify":
            paths = "FAIL" if FIELD_PATH_FAILURE in failures else "PASS"
        elif workflow.get("expected_action") == "report":
            paths = "not applicable"
    trace = score.get("tool_trace", {}).get("passed")
    return {
        "decision_checks": decision,
        "field_path_contract": paths,
        "tool_evidence": (
            "not evaluated" if trace is None else ("PASS" if trace else "FAIL")
        ),
        "strict_verdict": "PASS" if score["passed"] else "FAIL",
    }


def evaluation_details(run):
    """Human-readable explanation shared by comparison and offline evidence pages."""
    score = run["evaluation"]
    details = list(score.get("workflow", {}).get("failures", []))
    details += score.get("tool_trace", {}).get("failures", [])
    if score.get("helix_metric_errors"):
        details.append(f"Helix metric errors: {score['helix_metric_errors']}")
    if FIELD_PATH_FAILURE in details:
        details.append(
            "This is a strict field-reference mismatch. Review the submitted reference "
            "to decide whether it identifies the correct engineering input. The "
            "report does not convert it to an accepted path or change the verdict."
        )
    if not details and not score["passed"]:
        details.append("Failed verdict recorded without detailed failure reasons.")
    return details


def read_run(run_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Use a run ID, not a path.")
    directory = HERE / "runs" / run_id
    metadata = json.loads((directory / "metadata.json").read_text())
    if metadata.get("instrumentation") == "none":
        raise ValueError(
            "Compare the instrumented unchanged rerun with the instrumented candidate, not the no-NVIDIA first run."
        )
    files = ["metadata.json", "decision.json", "evaluation.json", "tool-calls.jsonl"]
    raw = {name: (directory / name).read_bytes() for name in files}
    meta = json.loads(raw["metadata.json"])
    score = json.loads(raw["evaluation.json"])
    if meta.get("status") != "submitted":
        raise ValueError(f"{run_id}: a submitted and evaluated run is required.")
    calls = [
        json.loads(line)
        for line in raw["tool-calls.jsonl"].splitlines()
        if line.strip()
    ]
    native = native_summary(directory / "copilot-native.jsonl")
    native["source"] = (Path("runs") / run_id / "copilot-native.jsonl").as_posix()
    config_path = directory / "configuration.json"
    config = json.loads(config_path.read_text()) if config_path.exists() else None
    for name in [
        "configuration.json",
        "copilot-native.jsonl",
        "native-correlation.json",
    ]:
        if (directory / name).exists():
            raw[name] = (directory / name).read_bytes()
    return {
        "run_id": run_id,
        "metadata": meta,
        "configuration": config,
        "decision": json.loads(raw["decision.json"]),
        "evaluation": score,
        "check_breakdown": evaluation_breakdown(score),
        "native": native,
        "metrics": {
            "passed": score["passed"],
            "screen_requests": sum(c["name"] == "screen_candidate" for c in calls),
            "skill_document_reads": sum(c["name"] == "read_skill" for c in calls),
            "blocked_screen_requests": sum(
                c["name"] == "screen_candidate"
                and c.get("result", {}).get("status") == "missing-input"
                for c in calls
            ),
            "logged_mcp_requests": sum(c["name"] != "submit_decision" for c in calls),
            "native_tool_calls": native["tool_spans"] if native["tool_spans"] else None,
            "skill_calculations": score["tool_trace"]["skill_calls"],
            "model_calls": native["model_spans"] if native["model_spans"] else None,
            "elapsed_s": round(meta["elapsed_s"], 2),
            "input_tokens": native["token_usage"]["input_tokens"],
            "output_tokens": native["token_usage"]["output_tokens"],
        },
        "evidence_sha256": {
            name: hashlib.sha256(data).hexdigest() for name, data in raw.items()
        },
    }


def validate_pair(before, after):
    b, a = before["metadata"], after["metadata"]
    if b.get("instrumentation") == "none" or a.get("instrumentation") == "none":
        raise ValueError(
            "Compare the instrumented unchanged rerun with the instrumented candidate, not the no-NVIDIA first run."
        )
    if b.get("instrumentation", "relay") != a.get("instrumentation", "relay"):
        raise ValueError("Instrumentation differs between runs.")
    if (b["variant"], a["variant"]) != ("baseline", "candidate"):
        raise ValueError("Expected a baseline BEFORE run and a candidate AFTER run.")
    for field in ["case_id", "case_sha256", "surface"]:
        if not b.get(field) or b[field] != a.get(field):
            raise ValueError(f"Cannot compare different or unknown {field}.")
    if b.get("input_source") != a.get("input_source"):
        raise ValueError("Study input files or their loader changed between runs.")
    if not b["provenance"].get("source_sha256") or b["provenance"][
        "source_sha256"
    ] != a["provenance"].get("source_sha256"):
        raise ValueError("Installed agent/skill source hashes differ or are missing.")
    grader = before["evaluation"].get("grader_sha256")
    if not grader or grader != after["evaluation"].get("grader_sha256"):
        raise ValueError("Evaluate both runs with the same grader before comparing.")
    notices = []
    if before["configuration"] and after["configuration"]:
        for field in [
            "model",
            "provider",
            "tools",
            "max_output_tokens",
            "mcp_server_sha256",
        ]:
            x, y = before["configuration"].get(field), after["configuration"].get(field)
            if x != y:
                raise ValueError(f"Runtime configuration differs: {field}.")
            if x is None:
                notices.append(f"{field} was not recorded; equality is unverified.")
    else:
        notices.append(
            "Full runtime configuration is unavailable. Confirm the same model, tools, and settings in the UI; this report does not verify them."
        )
    models = [set(r["native"]["models"]) - {"None"} for r in (before, after)]
    if all(models) and models[0] != models[1]:
        raise ValueError("Observed native model identities differ.")
    if not all(models):
        notices.append("Native model identity is not available for both runs.")
    notices.append(
        "Variant labels record the requested variant; for UI runs, verify that the corresponding custom agent was selected. The label does not switch instructions."
    )
    return notices


def compare_runs(before_id, after_id, output_dir=None):
    before, after = read_run(before_id), read_run(after_id)
    notices = validate_pair(before, after)
    out = (
        Path(output_dir)
        if output_dir
        else HERE
        / "reports"
        / ("pair-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ"))
    )
    if out.exists():
        raise ValueError(f"Output already exists; choose a new directory: {out}")
    out.mkdir(parents=True)

    def link(path):
        return Path(os.path.relpath(HERE / path, out)).as_posix()

    b, a = before["metrics"], after["metrics"]
    lines = [
        "# Before and after: " + before["metadata"]["case_id"],
        "",
        "The intended comparison is original workflow versus reviewed candidate instructions. Both runs use Relay; the optional no-NVIDIA opening is separate. This report measures execution; candidate authorship and optimizer provenance belong to the linked experiment record, not to the baseline/candidate labels. See instruction-capture limits below.",
        "",
        "| What changes | Before | After |",
        "|---|---|---|",
        "| Instructions | Community agent + original MCP workflow | Community agent + reviewed candidate workflow |",
        "| Case, installed skill code, grader | Recorded baseline | Verified identical |",
        "",
        f"[Original workflow]({link(Path('tool-workflow.md'))}) · [Walkthrough and candidate provenance]({link(Path('README.md'))})",
        "",
        "## Decision, output contract, and evidence",
        "",
        "These rows explain the existing evaluation. The strict verdict and optimizer score are unchanged. Passing the decision/workflow row does not establish that a noncanonical missing-field reference is semantically correct or that all narrative claims are correct.",
        "",
        "| Check | Before | After |",
        "|---|---|---|",
    ]
    for label, key in CHECK_LABELS:
        lines.append(
            f"| {label} | {before['check_breakdown'][key]} | {after['check_breakdown'][key]} |"
        )
    for name, run in [("Before", before), ("After", after)]:
        details = evaluation_details(run)
        lines += [
            "",
            f"**{name}:** action `{run['decision'].get('action', 'not recorded')}`.",
            "",
        ]
        lines.extend("- " + detail for detail in details)
        fields = run["decision"].get("missing_fields")
        if fields:
            lines += ["", "Submitted missing-field references:", "", "```text"]
            lines += [str(field) for field in fields]
            lines += ["```"]
    lines += [
        "",
        "## Execution counts",
        "",
        "| Measure | Before | After | Change |",
        "|---|---:|---:|---:|",
    ]
    for label, key in [
        ("Skill documents read", "skill_document_reads"),
        ("Screen requests", "screen_requests"),
        ("Screen requests rejected for missing inputs", "blocked_screen_requests"),
        ("Logged MCP requests, excluding submission", "logged_mcp_requests"),
        ("Native tool-call spans, including submission", "native_tool_calls"),
        ("Actual engineering skill calculations", "skill_calculations"),
        ("Native model calls", "model_calls"),
        ("Reported input tokens, summed across model calls", "input_tokens"),
        ("Reported output tokens, summed across model calls", "output_tokens"),
        ("Elapsed seconds", "elapsed_s"),
    ]:
        x, y = b[key], a[key]
        values = ["not captured" if v is None else str(v) for v in (x, y)]
        change = (
            "unknown"
            if x is None or y is None
            else (f"{y-x:+.2f}" if key == "elapsed_s" else f"{y-x:+d}")
        )
        lines.append(f"| {label} | {values[0]} | {values[1]} | {change} |")
    reduction = b["screen_requests"] - a["screen_requests"]
    lines += [
        "",
        f"Observed screen-request reduction: **{reduction}** (positive means fewer requests after). "
        + (
            "Both runs passed."
            if b["passed"] and a["passed"]
            else "At least one run failed the strict evaluation; inspect the breakdown above before claiming an engineering-correctness improvement."
        ),
        "",
        "The server request log records begin/read/screen calls; submission is saved separately in decision.json. Native tool spans include submission and may include other harness tools. Missing native counts mean not captured, not zero. Elapsed time runs from begin_case to submission and can include approval pauses; it is not model-only latency. One pair does not establish a speedup or cost saving.",
        "",
        "The shared guard blocks incomplete calculations in both variants. Zero calculations on incomplete-input cases is expected. Relay records the tool activity; Helix evaluates the actual decision and trace evidence. Reported input tokens include repeated context and may include cached input; they are not a billed-cost measurement.",
        "",
        "## Evidence and comparison limits",
        "",
        f"Recorded execution surface: `{before['metadata']['surface']}`.",
        "",
    ]
    for name, run in [("Before", before), ("After", after)]:
        path = Path("runs") / run["run_id"]
        lines += [
            f"- {name}: [{run['run_id']}]({link(path/'report.html')}) · [submission]({link(path/'decision.json')}) · [request log]({link(path/'tool-calls.jsonl')})"
        ]
    lines += [
        "",
        *["- " + n for n in notices],
        "",
        "Original run artifacts are retained; evidence hashes and configurations available at report time are saved in comparison.json. No upstream package was published.",
        "",
    ]
    snapshots = [
        HERE / "runs" / run["run_id"] / "instructions.md" for run in (before, after)
    ]
    if all(path.exists() for path in snapshots):
        diff = "".join(
            difflib.unified_diff(
                snapshots[0].read_text().splitlines(keepends=True),
                snapshots[1].read_text().splitlines(keepends=True),
                fromfile="before/instructions.md",
                tofile="after/instructions.md",
            )
        )
        (out / "instructions.diff").write_text(diff)
        lines += ["[Exact captured instruction difference](instructions.diff)", ""]
    else:
        lines += [
            "Exact instruction snapshots were not captured for this pair. For UI runs, confirm which agent exports were selected; variant labels alone do not verify their contents.",
            "",
        ]
    (out / "COMPARISON.md").write_text("\n".join(lines))
    (out / "comparison.json").write_text(
        json.dumps(
            {"before": before, "after": after, "comparison_notices": notices}, indent=2
        )
        + "\n"
    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", help="Baseline run ID from the first fresh chat")
    parser.add_argument("after", help="Candidate run ID from the second fresh chat")
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="New report directory; existing directories are not overwritten",
    )
    args = parser.parse_args()
    try:
        result = compare_runs(args.before, args.after, args.output_dir)
    except (ValueError, FileNotFoundError) as error:
        parser.exit(1, f"{error}\n")
    print(result / "COMPARISON.md")

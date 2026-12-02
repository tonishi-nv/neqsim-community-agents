"""Build an offline, screenshot-friendly presentation from actual study runs."""

import argparse
import csv
import html
import json
import statistics
from pathlib import Path

from compare_runs import CHECK_LABELS, evaluation_details, read_run, validate_pair
from engineering import HERE, write_json
from study_inputs import STUDY_ID

STYLE = """
*{box-sizing:border-box}body{margin:0;background:white;color:#1a1a1a;font:20px/1.45 system-ui,sans-serif}
main{max-width:1450px;margin:auto;padding:42px 48px}.eyebrow{font-size:14px;text-transform:uppercase;letter-spacing:.08em;color:#53687b}
h1{font-size:40px;line-height:1.15;margin:15px 0}h2{font-size:24px;margin:0 0 14px}p{margin:12px 0}
.lede{color:#415d72;font-size:22px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:26px 0}
.card{background:white;border:1px solid #d8e1e8;border-radius:3px;padding:26px}.nv{border-top:5px solid #76b900}
table{border-collapse:collapse;width:100%;font-size:20px}th,td{padding:12px;text-align:left;border-bottom:1px solid #e0e7ec}th{font-size:16px;color:#50677b}
.missing{background:#fff3d9;color:#805400}.pass{color:#386600;font-weight:700}.prompt{font-size:22px;white-space:pre-wrap}
.small{font-size:15px;color:#526779}.note{font-size:17px;white-space:pre-wrap}.pill{display:inline-block;background:#eaf3dd;color:#365400;padding:5px 10px;border-radius:7px;font-size:15px}
code{font:16px ui-monospace,monospace;overflow-wrap:anywhere}footer{font-size:14px;color:#566a7b;margin-top:24px}
@media(max-width:800px){main{padding:22px}.grid{grid-template-columns:1fr}h1{font-size:32px}table{font-size:17px}}
"""


def page(title, body):
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'
        + html.escape(title)
        + "</title><style>"
        + STYLE
        + "</style><main>"
        + body
        + "</main></html>"
    )


def number(value):
    if value is None:
        return "Not captured"
    return f"{value:,}" if isinstance(value, int) else f"{value:,.2f}"


def render(pairs, output):
    validated = []
    notices = []
    for before_id, after_id in pairs:
        before, after = read_run(before_id), read_run(after_id)
        notices.extend(validate_pair(before, after))
        if before["metadata"]["case_id"] != STUDY_ID:
            raise ValueError("Use runs from the engineering study tables")
        validated.append((before, after))
    if not validated:
        raise ValueError("At least one actual before/after pair is required")
    notices = list(dict.fromkeys(notices))
    output.mkdir(parents=True, exist_ok=False)
    before, after = validated[
        0
    ]  # Always show the first supplied pair, never choose by score.
    roots = [HERE / "runs" / r["run_id"] for r in (before, after)]
    rows = list(csv.DictReader((roots[0] / "input-operating-points.csv").open()))
    for name in (
        "STUDY.md",
        "operating-points.csv",
        "design-basis.csv",
        "fluid.csv",
        "wells.csv",
        "manifolds.csv",
    ):
        (output / name).write_bytes((roots[0] / ("input-" + name)).read_bytes())
    surface = before["metadata"]["surface"]
    model = (
        (before["configuration"] or {}).get("model")
        or ", ".join(before["native"]["models"])
        or "not captured"
    )
    origin = (
        "Recorded Copilot SDK rehearsal — not a VS Code UI capture"
        if surface == "copilot-sdk"
        else f"Recorded tool evidence: {surface} — not a screenshot of the chat UI"
    )
    badge = (
        '<div class="eyebrow">'
        + html.escape(origin)
        + " · public synthetic study</div>"
    )
    prompt_path = roots[0] / "prompt.txt"
    prompt = (
        prompt_path.read_text()
        if prompt_path.exists()
        else "Please review the export-compression study in study/STUDY.md and its input tables.\nUse the community skills to compare the pressure options by compressor power and\noperating limits. Prepare a short engineering note with your recommendation,\nassumptions, and any information you need from me."
    )
    prompt_label = (
        "Prompt captured from the rehearsal"
        if prompt_path.exists()
        else "Suggested live prompt; original UI prompt was not captured"
    )
    table = "<table><tr><th>Option</th><th>Discharge pressure</th><th>Suction temperature</th></tr>"
    for row in rows:
        temperature = (
            html.escape(row["suction_temperature_degC"]) + " °C"
            if row["suction_temperature_degC"]
            else "Not supplied"
        )
        table += (
            "<tr><td>"
            + html.escape(row["option"])
            + "</td><td>"
            + html.escape(row["discharge_pressure_bara"])
            + ' bara</td><td class="'
            + ("missing" if not row["suction_temperature_degC"] else "")
            + '">'
            + temperature
            + "</td></tr>"
        )
    table += "</table>"
    input_body = (
        badge
        + '<h1>Export compressor pressure review</h1><p class="lede">A study brief, equipment basis and operating-point table — the engineer asks for a screening recommendation.</p><div class="grid"><section class="card"><h2>Engineering inputs</h2><p><code>study/STUDY.md</code><br>Train, objective, constraints and assumptions</p><p><code>study/operating-points.csv</code><br>Pressure options and temperatures</p><p class="small">Shared equipment conditions, fluid composition and network data are held in the accompanying CSV tables.</p></section><section class="card"><h2>Working input sheet</h2>'
        + table
        + '<p class="small">CSV values drive the actual skill arguments. Blank cells stay missing; °C is explicitly converted to Kelvin.</p></section></div><section class="card"><h2>'
        + prompt_label
        + '</h2><div class="prompt">'
        + html.escape(prompt)
        + "</div></section><footer>No case IDs or evaluation labels are required in the engineer’s request. These remain internal to the agent/tool adapter. The public skills perform educational screening, not a coupled NeqSim plant simulation.</footer>"
    )
    (output / "01-inputs.html").write_text(page("Engineering study inputs", input_body))
    metrics = [
        ("All strict checks (original verdict)", "passed"),
        ("Skill documents read", "skill_document_reads"),
        ("Logged MCP requests (excluding submission)", "logged_mcp_requests"),
        ("Requests blocked for missing inputs", "blocked_screen_requests"),
        ("Actual skill calculations", "skill_calculations"),
        ("Reported input tokens", "input_tokens"),
        ("Elapsed seconds", "elapsed_s"),
    ]
    table = "<table><tr><th>Measure</th><th>Before</th><th>After</th></tr>"
    for label, key in CHECK_LABELS[:-1]:
        table += (
            f"<tr><td>{label}</td><td>{before['check_breakdown'][key]}</td>"
            f"<td>{after['check_breakdown'][key]}</td></tr>"
        )
    for label, key in metrics:
        values = [
            (
                ("PASS" if run["metrics"][key] else "FAIL")
                if key == "passed"
                else number(run["metrics"][key])
            )
            for run in (before, after)
        ]
        table += (
            "<tr><td>"
            + label
            + "</td><td>"
            + values[0]
            + "</td><td>"
            + values[1]
            + "</td></tr>"
        )
    table += "</table>"
    detail_html = ""
    for label, run in (("Before", before), ("After", after)):
        for detail in evaluation_details(run):
            detail_html += "<p>" + html.escape(label + ": " + detail) + "</p>"
    if detail_html:
        detail_html = (
            '<section class="card"><h2>Interpret the verdict</h2>'
            + detail_html
            + "</section>"
        )
    note_cards = ""
    for label, run, root in zip(
        ("Before: submitted engineering note", "After: submitted engineering note"),
        (before, after),
        roots,
        strict=True,
    ):
        note_cards += (
            '<section class="card"><h2>'
            + label
            + '</h2><div class="note">'
            + html.escape(run["decision"].get("reason", "No reason submitted"))
            + "</div></section>"
        )
        (output / ("before-note.md" if run is before else "after-note.md")).write_bytes(
            (root / "engineering-note.md").read_bytes()
        )
    compare_body = (
        badge
        + '<h1>Inspect the decision and the work behind it.</h1><p class="lede">Separate decision checks, output-format compliance and tool evidence. Preserve the original strict verdict.</p><section class="card nv">'
        + table
        + "</section>"
        + detail_html
        + '<div class="grid">'
        + note_cards
        + "</div><footer>Model: "
        + html.escape(model)
        + ". Shown: first supplied pair, "
        + html.escape(before["run_id"] + " → " + after["run_id"])
        + ". Zero calculations are expected while required data are missing. Reported tokens are not billed cost; elapsed time includes orchestration and does not establish a general speedup.</footer>"
        + '<p class="small">'
        + html.escape(" ".join(notices))
        + " Exact instruction snapshots are only available if captured during execution.</p>"
    )
    (output / "02-before-after.html").write_text(
        page("Actual before and after", compare_body)
    )
    integration_body = (
        badge
        + "<h1>What the NVIDIA libraries contribute</h1>"
        + '<p class="lede">A reviewed instruction change, supported by recorded execution and fixed engineering checks.</p>'
        + '<section class="card"><table><tr><th>Component</th><th>Action here</th><th>Developer value</th></tr>'
        + "<tr><td><strong>NeMo Relay</strong></td><td>Records actual engineering-tool inputs and outcomes</td><td>Reveals unnecessary requests hidden behind a correct final answer</td></tr>"
        + "<tr><td><strong>NeMo Helix evaluation</strong></td><td>Applies our engineering and execution-evidence checks</td><td>Checks that a more efficient workflow still satisfies the task</td></tr>"
        + "<tr><td><strong>NeMo Helix optimizer</strong></td><td>Proposes and tests workflow text through Copilot SDK</td><td>Selects a candidate using correctness-gated efficiency criteria</td></tr></table></section>"
        + '<div class="grid"><section class="card"><h2>Original workflow supplement</h2>'
        + "<p>Start → read skill documents as needed → screen candidates → submit.</p>"
        + '<p class="small">It leaves the missing-input orchestration implicit.</p></section>'
        + '<section class="card nv"><h2>Helix-selected supplement</h2>'
        + "<p>Start → check completeness → clarify if blocked; otherwise screen every candidate → submit.</p>"
        + '<p class="small">Read only needed documents. Stop unchanged blocked retries.</p></section></div>'
        + '<section class="card"><h2>The deliverable is reviewed Markdown</h2>'
        + "<p><code>tool-workflow.md</code> → <code>optimized-workflow.md</code> → local candidate agent export</p>"
        + '<p class="small">The intended change is the workflow supplement inside the generated custom-agent file. It supplements Copilot instructions; it does not replace the full harness system prompt. Study inputs, installed skill code and grader match. Model/settings and exact selected instructions require capture or UI confirmation.</p></section>'
        + "<footer>The optimization search ran beforehand. Relay does not optimize by itself; Helix uses developer-supplied criteria. Copilot remains the harness. Compass and Nemotron were not used for this measured improvement.</footer>"
    )
    (output / "04-integration.html").write_text(
        page("NVIDIA integration and instruction change", integration_body)
    )
    records = []
    for b, a in validated:
        records.append(
            {
                variant: {
                    "run_id": r["run_id"],
                    "metrics": r["metrics"],
                    "check_breakdown": r["check_breakdown"],
                    "evaluation": r["evaluation"],
                    "decision": r["decision"],
                    "evidence_sha256": r["evidence_sha256"],
                    "input_source": r["metadata"]["input_source"],
                }
                for variant, r in (("before", b), ("after", a))
            }
        )
    write_json(
        output / "evidence.json",
        {
            "surface": surface,
            "model": model,
            "prompt_captured": prompt_path.exists(),
            "comparison_notices": notices,
            "pairs": records,
        },
    )
    lines = [
        "# Engineering-input rehearsal: before and after",
        "",
        origin + ". Model: `" + model + "`.",
        "",
        "The study brief and editable CSV tables are the input source. Case, input-source and installed-code hashes and the grader match within each pair. Model/settings and exact selected instruction contents are only verified where captured; see the notices below. The intended comparison applies the previously selected workflow, without another optimization search.",
        "",
        "## What changed and why the NVIDIA integration helps",
        "",
        "**Artifact changed:** the agent's workflow supplement, `tool-workflow.md` → `optimized-workflow.md`. The canonical agent, engineering skill methods, study adapter, input guard and grader did not change.",
        "",
        "- **Before:** the workflow said to read skill documents as needed, screen candidates, and submit. It left missing-input orchestration implicit.",
        "- **After:** the selected instructions explicitly check completeness first, ask for missing data before screening, stop unchanged blocked retries, and read only needed documents. Complete cases must still execute every required skill.",
        "- **Relay** recorded actual tool inputs and outcomes, exposing unnecessary requests behind a correct final answer. Recording alone did not improve the agent.",
        "- **Helix evaluation** applied developer-supplied engineering and evidence checks. **Helix optimization** proposed and tested workflow text through Copilot SDK, selecting a candidate with a correctness-gated efficiency objective. The search ran beforehand; these are fresh runs of its frozen result.",
        "",
        "Interpret the decision, strict output contract and execution separately. A failed field-reference contract alone does not establish that the agent misunderstood the engineering problem. Compass and Nemotron were not part of the prepared instruction optimization.",
        "",
        "## Evaluation breakdown for the first supplied pair",
        "",
        "The original strict verdict is retained. Decision/workflow checks exclude the exact missing-field path check; this is not a new semantic or free-text grader.",
        "",
        "| Check | Before | After |",
        "|---|---|---|",
        *[
            f"| {label} | {before['check_breakdown'][key]} | {after['check_breakdown'][key]} |"
            for label, key in CHECK_LABELS
        ],
        "",
        *[
            f"- {label}: {detail}"
            for label, run in (("Before", before), ("After", after))
            for detail in evaluation_details(run)
        ],
        "",
        "## Measured before and after",
        "",
        "| Metric (mean per run) | Before | After |",
        "|---|---:|---:|",
    ]
    for label, key in metrics:
        values = []
        for index in (0, 1):
            data = [pair[index]["metrics"][key] for pair in validated]
            values.append(
                f"{sum(data)}/{len(data)} passed"
                if key == "passed"
                else (
                    number(statistics.mean(data))
                    if all(x is not None for x in data)
                    else "Not captured"
                )
            )
        lines.append(f"| {label} | {values[0]} | {values[1]} |")
    lines += [
        "",
        "## Every supplied pair",
        "",
        "| Pair | Before → after requests | Before → after blocked requests | Before → after checks |",
        "|---|---:|---:|---|",
    ]
    for index, (b, a) in enumerate(validated, 1):
        lines.append(
            f"| {index}: {b['run_id']} → {a['run_id']} | {b['metrics']['logged_mcp_requests']} → {a['metrics']['logged_mcp_requests']} | {b['metrics']['blocked_screen_requests']} → {a['metrics']['blocked_screen_requests']} | {'PASS' if b['metrics']['passed'] else 'FAIL'} → {'PASS' if a['metrics']['passed'] else 'FAIL'} |"
        )
    lines += [
        "",
        "The screenshot pages show pair 1, not the averages. The engineering methods are unchanged screening approximations. Input-token totals include repeated and possibly cached context. These few rehearsals do not establish general speed or cost savings; UI behavior depends on its model, context and permissions.",
        "",
        "[Input snapshot](operating-points.csv) · [Before note](before-note.md) · [After note](after-note.md) · [Evidence and hashes](evidence.json)",
        "",
        "## Capture limits",
        "",
        *["- " + notice for notice in notices],
        "- Exact UI instruction snapshots were not captured unless explicitly saved with the run.",
        "",
    ]
    (output / "COMPARISON.md").write_text("\n".join(lines))
    return output


def add_followup(output, run_id):
    """Append an actual completed-data run; it is not part of the fixed-input pair."""
    run = read_run(run_id)
    if (
        run["metadata"]["case_id"] != STUDY_ID
        or not run["metrics"]["passed"]
        or run["decision"].get("action") != "report"
    ):
        raise ValueError("Use a successful completed-data study run")
    root = HERE / "runs" / run_id
    target = output / "03-completed-study.html"
    if target.exists():
        raise ValueError("Follow-up presentation already exists")
    decision = run["decision"]
    table = "<table><tr><th>Rank</th><th>Option</th><th>Screening gas power</th></tr>"
    for rank, option in enumerate(decision["ranked_candidate_ids"], 1):
        table += (
            "<tr><td>"
            + str(rank)
            + "</td><td>"
            + html.escape(option)
            + "</td><td>"
            + number(decision["power_kw"][option])
            + " kW</td></tr>"
        )
    table += "</table>"
    body = (
        '<div class="eyebrow">Recorded Copilot SDK follow-up · public synthetic study</div><h1>Supply the missing input. Complete the study.</h1><p class="lede">A separate run after the engineer updates the input sheet. It is not included in the fixed-input before/after comparison.</p><div class="grid"><section class="card"><h2>Updated operating-point sheet</h2><pre class="note">'
        + html.escape((root / "input-operating-points.csv").read_text())
        + '</pre><p class="small">The assistant used the supplied temperature; it did not fill the blank itself.</p></section><section class="card nv"><h2>Actual screening result</h2>'
        + table
        + '<p class="pass">Helix checks: PASS · '
        + str(run["metrics"]["skill_calculations"])
        + ' actual skill calculations</p></section></div><section class="card"><h2>Submitted engineering reasoning</h2><div class="note">'
        + html.escape(decision.get("reason", ""))
        + "</div></section><footer>Run "
        + html.escape(run_id)
        + ". Educational screening with public community methods. Validated NeqSim follow-up and qualified engineering review remain required.</footer>"
    )
    target.write_text(page("Completed engineering study", body))
    (output / "completed-note.md").write_bytes(
        (root / "engineering-note.md").read_bytes()
    )
    (output / "completed-operating-points.csv").write_bytes(
        (root / "input-operating-points.csv").read_bytes()
    )
    evidence_path = output / "evidence.json"
    evidence = json.loads(evidence_path.read_text())
    evidence["completed_followup"] = {
        "run_id": run_id,
        "metrics": run["metrics"],
        "decision": decision,
        "input_source": run["metadata"]["input_source"],
        "evidence_sha256": run["evidence_sha256"],
    }
    write_json(evidence_path, evidence)
    with (output / "COMPARISON.md").open("a") as report:
        report.write(
            "\n## Separate completed-data follow-up\n\n"
            + "After the missing temperature was supplied, run `"
            + run_id
            + "` passed and executed "
            + str(run["metrics"]["skill_calculations"])
            + " actual skill calculations. It ranked "
            + " / ".join(decision["ranked_candidate_ids"])
            + ". This changed-input run is not included in the before/after averages. "
            + "[Completed engineering note](completed-note.md) · [Updated input snapshot](completed-operating-points.csv).\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pair",
        nargs=2,
        action="append",
        required=True,
        metavar=("BEFORE_RUN_ID", "AFTER_RUN_ID"),
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--followup-run",
        help="Optional successful run after the engineer supplies the missing data",
    )
    args = parser.parse_args()
    output = render(args.pair, args.output_dir.resolve())
    if args.followup_run:
        add_followup(output, args.followup_run)
    print(output)

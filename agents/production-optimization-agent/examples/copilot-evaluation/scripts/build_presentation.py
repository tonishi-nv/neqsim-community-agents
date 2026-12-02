"""Build the editable, offline PowerPoint from the reviewed demo and UI evidence.

Run with a Python environment containing python-pptx. No inference is performed.
The user explicitly authorized this local authoring route.
"""

import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "presentation"
GREEN = "76B900"
INK = "1A1A1A"
GRAY = "56616A"
LINE = "D8DDE0"
PALE = "F3F7EC"
LIGHT = "F6F7F8"
AMBER = "936300"
FONT = "Arial"


def rgb(value):
    return RGBColor.from_string(value)


def text(slide, x, y, w, h, content, size=21, color=INK, bold=False, url=None):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.01)
    for index, line in enumerate(content.split("\n")):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.space_after = Pt(8)
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = rgb(color)
        run = p.add_run()
        run.text = line
        if url:
            run.hyperlink.address = url
    return shape


def rect(slide, x, y, w, h, fill="FFFFFF", line=LINE):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(0.7)
    for effect in shape._element.xpath("./p:style/a:effectRef"):
        effect.set("idx", "0")
    return shape


def panel(slide, x, y, w, h, heading, body, green=False, size=20):
    rect(slide, x, y, w, h, PALE if green else LIGHT)
    text(slide, x + 0.18, y + 0.16, w - 0.36, 0.45, heading, 21, bold=True)
    text(slide, x + 0.18, y + 0.76, w - 0.36, h - 0.86, body, size)


def placeholder(slide, x, y, w, h, letter, description):
    rect(slide, x, y, w, h, LIGHT)
    text(slide, x + 0.2, y + 0.2, w - 0.4, 0.4, "SCREENSHOT " + letter, 12, GRAY, True)
    text(slide, x + 0.2, y + 0.85, w - 0.4, h - 1.05, description, 18, GRAY)


def table(slide, x, y, widths, rows, row_h=0.64, size=19):
    total = sum(widths)
    for ri, row in enumerate(rows):
        rect(slide, x, y + ri * row_h, total, row_h, LIGHT if ri == 0 else "FFFFFF")
        offset = x
        for ci, value in enumerate(row):
            color = AMBER if str(value) == "FAIL" else INK
            text(
                slide,
                offset + 0.12,
                y + ri * row_h + 0.12,
                widths[ci] - 0.24,
                row_h - 0.16,
                str(value),
                size if ri else size - 1,
                color,
                ri == 0,
            )
            offset += widths[ci]


def main():
    evidence = json.loads((OUT / "live-ui/evidence.json").read_text())
    pair = evidence["pairs"][0]
    before, after = pair["before"], pair["after"]
    b, a = before["metrics"], after["metrics"]
    manuscript = (OUT / "DEMO-DRAFT.md").read_text()
    sections = re.split(r"(?m)^## ", manuscript)[1:]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333333), Inches(7.5)
    prs.core_properties.title = (
        "Engineering agents in Copilot: evidence to improved instructions"
    )
    prs.core_properties.subject = "Equinor developer demo — public synthetic screening"
    prs.core_properties.author = "NVIDIA Solution Architecture"

    def new(title, subtitle, source, notes_index):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb("FFFFFF")
        rect(slide, 0.5, 0.42, 0.08, 0.35, GREEN, GREEN)
        text(
            slide,
            0.72,
            0.43,
            11.6,
            0.25,
            "EQUINOR  /  ENGINEERING AGENT DEMO",
            11,
            GRAY,
            True,
        )
        text(slide, 0.7, 0.96, 12, 0.76, title, 31, bold=True)
        text(slide, 0.72, 1.78, 11.85, 0.7, subtitle, 18, GRAY)
        rect(slide, 0.72, 6.99, 11.9, 0.012, LINE, LINE)
        text(slide, 0.72, 7.12, 11.4, 0.22, source, 9, GRAY)
        text(slide, 12.2, 7.1, 0.4, 0.26, f"{len(prs.slides):02d}", 10, GRAY)
        slide.notes_slide.notes_text_frame.text = (
            sections[notes_index]
            + "\n\nUI evidence run IDs:\nBefore: "
            + before["run_id"]
            + "\nAfter: "
            + after["run_id"]
            + "\nUI model identity, token usage and exact instruction snapshots were not captured."
        )
        return slide

    s = new(
        "Improve the engineering workflow inside Copilot",
        "A production-screening example using community skills, NeMo Relay and NeMo Helix.",
        "Draft · 2 December 2026 · Public synthetic study · Actual UI pair; backend model not captured",
        0,
    )
    text(
        s,
        0.8,
        2.75,
        7.1,
        1.2,
        "Keep the engineer’s task.\nInspect the agent’s work.",
        32,
        bold=True,
    )
    text(
        s,
        0.8,
        4.3,
        6.7,
        1.45,
        "Study files → Copilot + skills\nRecorded execution → tested instruction change",
        23,
    )
    rect(s, 8.45, 2.7, 4.1, 3.5, PALE)
    text(
        s,
        8.75,
        3.05,
        3.5,
        1.0,
        f"{b['logged_mcp_requests']} → {a['logged_mcp_requests']}",
        56,
        bold=True,
    )
    text(
        s,
        8.75,
        4.24,
        3.45,
        1.5,
        "Logged tool requests\nSame useful clarification\nOne recorded VS Code pair",
        20,
    )

    s = new(
        "Start with the engineer’s study and input tables",
        "Three pressure options. One missing temperature. A screening note is the deliverable.",
        "Source: presentation/live-ui/operating-points.csv and STUDY.md · Educational screening",
        1,
    )
    table(
        s,
        0.75,
        2.7,
        [1.15, 2.5, 2.8],
        [
            ["Option", "Discharge", "Suction temp."],
            ["A", "90 bara", "40 °C"],
            ["B", "100 bara", "40 °C"],
            ["C", "110 bara", "Not supplied"],
        ],
        0.68,
    )
    text(
        s,
        0.8,
        5.6,
        6.7,
        0.95,
        "Basis: 30 bara suction · 9.03 kg/s\n5,000 kW driver rating",
        21,
    )
    placeholder(
        s,
        7.75,
        2.7,
        4.8,
        3.8,
        "A",
        "Repository Explorer, STUDY.md and operating-points.csv.\n\nKeep option C’s blank temperature visible.",
    )

    s = new(
        "Ask the same question in two fresh chats",
        "Keep the selected model, tools and input files fixed. Change the custom-agent instructions.",
        "Source: PRESENTER.md · This is the walkthrough prompt, not a native UI prompt export",
        2,
    )
    rect(s, 0.75, 2.6, 7.1, 2.95, LIGHT)
    text(
        s,
        0.95,
        2.83,
        6.68,
        2.5,
        "Please review the export-compression study in study/STUDY.md and its input tables.\nUse the community skills to compare the pressure options by compressor power and operating limits. Prepare a short engineering note with your recommendation, assumptions, and any information you need from me.",
        21,
    )
    placeholder(
        s,
        8.15,
        2.6,
        4.4,
        2.95,
        "B",
        "Actual Copilot prompt, selected custom agent and selected model.",
    )
    table(
        s,
        0.75,
        5.85,
        [4.0, 4.0, 3.8],
        [
            ["Optional opening", "Measured before", "Measured after"],
            ["No NVIDIA libraries", "Original + Relay", "Candidate + Relay"],
        ],
        0.43,
        16,
    )

    s = new(
        "Four MCP tools connect Copilot to existing skills",
        "The MCP adapter is demo code. The community skill implementations are reused unchanged.",
        "Source: scripts/mcp_server.py · README.md tool registry",
        3,
    )
    table(
        s,
        0.75,
        2.6,
        [2.7, 4.1],
        [
            ["MCP tool", "Purpose"],
            ["begin_case", "Load and freeze study inputs"],
            ["read_skill", "Read needed skill guidance"],
            ["screen_candidate", "Run four methods for one option"],
            ["submit_decision", "Save clarification or recommendation"],
        ],
        0.65,
        17,
    )
    panel(
        s,
        8.0,
        2.6,
        4.55,
        3.25,
        "Existing screening methods",
        "Separator modelling\nNetwork routing\nCompressor operating window\nCompressor power",
        size=19,
    )
    text(
        s,
        0.8,
        6.13,
        11.6,
        0.5,
        "Shared Python guard: incomplete case input blocks screening in both variants.",
        21,
        bold=True,
    )

    s = new(
        "The baseline reached clarification after extra calls",
        "The final answer identified the right missing input. Its route to that answer contained avoidable work.",
        "Source: UI baseline 20261202T190233-79cdf7352a · tool-calls.jsonl",
        4,
    )
    rows = [
        ["Recorded sequence", "Count"],
        ["Open case", "1"],
        ["Read skill documents", str(b["skill_document_reads"])],
        ["Screen A, B, C, then A again", str(b["blocked_screen_requests"])],
        ["Total before submission", str(b["logged_mcp_requests"])],
    ]
    table(s, 0.75, 2.6, [5.4, 1.2], rows, 0.65, 19)
    placeholder(
        s,
        7.7,
        2.6,
        4.85,
        3.25,
        "C",
        "Baseline tool timeline.\n\nShow all four missing-input blocks and the run ID.",
    )
    text(
        s,
        0.8,
        6.12,
        11.7,
        0.5,
        "All four screening requests were blocked. No engineering calculations ran.",
        21,
        bold=True,
    )

    s = new(
        "Separate the engineering decision from output format",
        "Both submissions request option C’s suction temperature. The strict verdict remains unchanged.",
        "Source: saved evaluation.json and decision.json for both UI runs · No regrading",
        5,
    )
    table(
        s,
        0.75,
        2.65,
        [8.0, 1.9, 1.9],
        [
            ["Check", "Before", "After"],
            ["Decision/workflow checks excluding field paths", "PASS", "PASS"],
            ["Missing-field path contract", "FAIL", "PASS"],
            ["Tool evidence", "PASS", "PASS"],
            ["Original strict verdict", "FAIL", "PASS"],
        ],
        0.58,
        18,
    )
    text(
        s,
        0.8,
        5.8,
        11.6,
        0.85,
        "Before: a readable CSV reference. After: the required internal JSON path.\nThis is a contract mismatch—not evidence of an engineering misunderstanding.",
        20,
    )

    s = new(
        "Relay records; Helix tests and selects instructions",
        "The optimization search ran beforehand through Copilot SDK with NVIDIA-hosted Sol.",
        "Sources: docs/relay-explained.md · docs/helix-explained.md · Saved optimizer provenance",
        6,
    )
    panel(
        s,
        0.75,
        2.65,
        3.72,
        1.7,
        "1  Record execution",
        "Relay captures tool calls and outcomes.",
        size=20,
    )
    panel(
        s,
        4.8,
        2.65,
        3.72,
        1.7,
        "2  Propose text",
        "Sol rewrites or combines workflow instructions.",
        size=20,
    )
    panel(
        s,
        8.85,
        2.65,
        3.72,
        1.7,
        "3  Test candidates",
        "Fresh Copilot runs. Helix runs our Python checks.",
        size=20,
    )
    panel(
        s,
        0.75,
        4.72,
        5.7,
        1.7,
        "4  Select by measured score",
        "Helix’s genetic algorithm manages the search; correctness gates efficiency.",
        green=True,
        size=19,
    )
    panel(
        s,
        6.8,
        4.72,
        5.75,
        1.7,
        "5  Review and package",
        "A separate script writes the selected text into the candidate agent file.",
        size=19,
    )

    s = new(
        "The changed Markdown becomes custom-agent guidance",
        "Prompt optimization changes a workflow supplement. It does not replace Copilot’s complete system prompt.",
        "Sources: scripts/configure_integration.py · scripts/run_copilot.py · VS Code custom-agent documentation",
        7,
    )
    rect(s, 0.75, 2.55, 11.8, 0.65, LIGHT)
    text(
        s,
        0.95,
        2.7,
        11.3,
        0.4,
        "Shared: canonical AGENT.md body + common study-adapter.md",
        22,
        bold=True,
    )
    panel(
        s,
        0.75,
        3.5,
        5.7,
        1.75,
        "Before: + tool-workflow.md",
        "→ production-optimization-observed.agent.md",
        size=17,
    )
    panel(
        s,
        6.8,
        3.5,
        5.75,
        1.75,
        "After: + optimized-workflow.md",
        "→ production-optimization-observed-candidate.agent.md",
        green=True,
        size=17,
    )
    text(
        s,
        0.8,
        5.6,
        11.65,
        1.05,
        "Select the generated candidate → start a fresh chat → send the same request.\nCanonical AGENT.md, SKILL.md files, skill code and model weights stay unchanged.",
        20,
    )

    s = new(
        "Explicit stopping rules explain the reduced work",
        "The observed behavior matches the selected completeness-first instructions; one pair is not a causal guarantee.",
        "Source: optimized-workflow.md, steps 2–4 · Exact diff in evidence/helix-optimization/workflow.diff",
        8,
    )
    table(
        s,
        0.75,
        2.6,
        [3.75, 3.6],
        [
            ["Selected guidance", "Expected effect"],
            ["Check completeness first", "Spot missing data before screening"],
            ["Read only needed guidance", "Avoid unnecessary document reads"],
            ["Stop unchanged blocked retries", "Do not repeat A/B/C attempts"],
            ["Complete data: run all skills", "Preserve required calculations"],
        ],
        0.72,
        17,
    )
    placeholder(
        s,
        8.45,
        2.6,
        4.1,
        3.6,
        "D",
        "Actual workflow diff.\n\nFocus on completeness, needed documentation and stopping rules.",
    )

    s = new(
        "The candidate used one request before submission",
        "Open case → identify missing temperature → submit clarification.",
        "Actual UI pair · Native model identity and token counts not captured · One pair does not establish general savings",
        9,
    )
    table(
        s,
        0.75,
        2.6,
        [4.8, 1.25, 1.25],
        [
            ["Observed measure", "Before", "After"],
            [
                "Skill-document reads",
                b["skill_document_reads"],
                a["skill_document_reads"],
            ],
            [
                "Blocked screening requests",
                b["blocked_screen_requests"],
                a["blocked_screen_requests"],
            ],
            [
                "Logged requests, excluding submission",
                b["logged_mcp_requests"],
                a["logged_mcp_requests"],
            ],
            ["Actual calculations", b["skill_calculations"], a["skill_calculations"]],
            ["Elapsed seconds", f"{b['elapsed_s']:.2f}", f"{a['elapsed_s']:.2f}"],
        ],
        0.58,
        17,
    )
    placeholder(
        s,
        8.4,
        2.6,
        4.15,
        3.48,
        "E",
        "Actual candidate chat.\n\nShow the selected agent, clarification and run ID.",
    )
    text(
        s,
        0.8,
        6.25,
        11.6,
        0.4,
        "Elapsed time includes orchestration and possible approval pauses. Confirm UI model/settings.",
        17,
        GRAY,
    )

    s = new(
        "Supply the missing temperature and complete the study",
        "Separate SDK follow-up: the engineer supplies 40 °C for option C, then runs the candidate again.",
        "Source: presentation/completed-note.md · Separate Sol/Copilot SDK run, not part of the UI comparison",
        10,
    )
    complete = json.loads((OUT / "evidence.json").read_text())["completed_followup"]
    decision = complete["decision"]
    table(
        s,
        0.75,
        2.6,
        [1.5, 3.0],
        [["Option", "Screening gas power"]]
        + [
            [k, f"{decision['power_kw'][k]:,.2f} kW"]
            for k in decision["ranked_candidate_ids"]
        ],
        0.65,
        19,
    )
    text(
        s,
        0.8,
        5.55,
        5.6,
        0.85,
        "12 skill calculations executed.\nChecks passed; rank A / B / C.",
        22,
        bold=True,
    )
    placeholder(
        s,
        6.8,
        2.6,
        5.75,
        3.8,
        "F",
        "Completed engineering note.\n\nUse the saved SDK evidence, or replace with an evaluated UI follow-up and label its run ID.",
    )

    s = new(
        "Release reviewed changes through the existing workflow",
        "Maintainers evaluate and review changes. Engineers continue consuming agents and skills.",
        "Discussion: choose a real recurring workflow issue that engineers can independently judge",
        11,
    )
    steps = [
        ("1  Collect evidence", "Approved traces from real engineering work."),
        (
            "2  Define the checks",
            "Representative tasks and domain acceptance criteria.",
        ),
        ("3  Test instructions", "Generate candidates and run regression cases."),
        (
            "4  Validate separately",
            "Held-out cases, full calculations and failure review.",
        ),
        (
            "5  Review the change",
            "Choose agent guidance, skill text, tool code or schema.",
        ),
        ("6  Release through Git", "Version the reviewed package; engineers update."),
    ]
    for i, (heading, body) in enumerate(steps):
        panel(
            s,
            0.75 + (i % 3) * 4.05,
            2.6 + (i // 3) * 2.0,
            3.72,
            1.72,
            heading,
            body,
            green=i == 5,
            size=19,
        )

    s = new(
        "Reference: correctness gates the search objective",
        "The LLM proposes text. Code measures behavior. The genetic algorithm selects candidates.",
        "Source: scripts/optimize_workflow.py: score_runs · Held-out optimizer report",
        12,
    )
    panel(
        s,
        0.75,
        2.6,
        6.0,
        3.8,
        "Custom objective in this demo",
        "Any strict check fails → score = 0\nOtherwise reward:\n• fewer logged MCP requests\n• lower cumulative input tokens\n• fewer blocked requests (small term)",
        green=True,
        size=21,
    )
    panel(
        s,
        7.1,
        2.6,
        5.45,
        3.8,
        "Separate SDK validation",
        "Train: 2 cases; validate: 4 other cases × 2 reps.\nBoth variants passed 8/8.\nMean requests: 8.00 → 3.88.\nTime: 13.13 → 13.28 s; no speedup.\nDo not mix these with the UI pair.",
        size=19,
    )

    s = new(
        "Reference: evidence, assumptions and offline sources",
        "The deck embeds its text and diagrams. Screenshot spaces are editable placeholders.",
        "Draft · No automatic upstream publication · No Compass, Switchyard or Nemotron contribution to these results",
        13,
    )
    table(
        s,
        0.75,
        2.6,
        [3.15, 8.65],
        [
            ["Evidence", "What it supports"],
            [
                "UI comparison report",
                "Actual UI counts; original verdict and field-format explanation",
            ],
            [
                "UI evidence JSON",
                "Saved decisions, evaluations, run IDs and evidence hashes",
            ],
            [
                "Selected workflow + exact diff",
                "Exact selected instruction change; not a UI prompt snapshot",
            ],
            [
                "Optimizer evidence",
                "Separate Sol/Copilot SDK search and held-out results",
            ],
            [
                "Presenter guide + manuscript",
                "Reproduction commands, speaker notes and capture checklist",
            ],
        ],
        0.54,
        15,
    )
    text(
        s,
        0.8,
        6.05,
        11.6,
        0.65,
        "Limits: synthetic screening; no comprehensive prose grading; UI model/settings unverified.\nA strict field-format failure is not automatically an engineering failure.",
        17,
        GRAY,
    )
    # Sources remain clickable, but no network access is needed to present the deck.
    for idx, (label, url) in enumerate(
        [
            (
                "Relay docs",
                "https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview",
            ),
            (
                "Helix docs",
                "https://docs.nvidia.com/nemo-helix/v0.9/documentation/agents/optimize-agents",
            ),
            (
                "Copilot agents",
                "https://code.visualstudio.com/docs/agent-customization/custom-agents",
            ),
        ]
    ):
        text(s, 7.6 + idx * 1.65, 6.73, 1.6, 0.23, label, 10, GRAY, url=url)

    # All content is native editable text/shapes; screen captures can be pasted later.
    for slide in prs.slides:
        for shape in slide.shapes:
            assert shape.left >= 0 and shape.top >= 0
            assert shape.left + shape.width <= prs.slide_width + Inches(0.01)
            assert shape.top + shape.height <= prs.slide_height + Inches(0.01)
    target = OUT / "equinor-copilot-engineering-demo-draft.pptx"
    prs.save(target)
    print(target)
    print(
        f"{len(prs.slides)} slides; editable text, tables, diagrams and speaker notes"
    )


if __name__ == "__main__":
    main()

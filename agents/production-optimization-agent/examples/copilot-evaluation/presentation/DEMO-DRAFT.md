# Improve the workflow engineers already use

Presentation manuscript for Equinor engineers and developers. Updated with the
actual VS Code tool records from 2 December 2026. This manuscript accompanies the
[editable PowerPoint](equinor-copilot-engineering-demo-draft.pptx) and
[offline PDF](equinor-copilot-engineering-demo-draft.pdf).
It follows [PRESENTER.md](../PRESENTER.md).

**Design:** 16:9, white background, charcoal text, NVIDIA green `#76B900` for one
accent rule or the changed instruction. Use plain tables and diagrams, no stock
imagery. Keep screenshot placeholders until genuine UI captures are available.
The linked PNGs are offline evidence renderings, not fabricated chat screenshots.

**Evidence:** one UI pair, baseline `20261202T190233-79cdf7352a`, candidate
`20261202T215457-4f3b0b9831`. The exact backend model and instruction snapshots were
not captured. Keep the earlier Sol/Copilot SDK optimization and completed-data
recordings clearly labelled as separate evidence.

## 01 — Keep Copilot and the community packages; improve how they are used

**On slide**

Engineering study → Copilot + community skills → execution evidence → tested instructions.

We will show one small change that removes unnecessary tool requests while keeping
the engineer's task and numerical methods the same.

**Show:** the repository root, with `agents/production-optimization-agent/AGENT.md`,
`agent.yaml`, and `examples/copilot-evaluation/` visible.

**Screenshot placeholder A:** VS Code Explorer and selected custom-agent name.
Exclude unrelated files and personal account details.

**Say:** “This starts with the packages you already publish. We are testing how an
agent uses existing screening skills, not introducing a new thermodynamic solver.”

## 02 — The input looks like an engineering study

**On slide**

Review three export-compressor pressure options using `STUDY.md` and editable CSVs.

| Option | Discharge pressure | Suction temperature |
|---|---:|---:|
| A | 90 bara | 40 °C |
| B | 100 bara | 40 °C |
| C | 110 bara | Not supplied |

Shared basis: 30 bara suction, 9.03 kg/s mass flow, 5,000 kW driver rating.
Deliverable: a screening comparison, assumptions, and any missing information.

**Show:** [offline inputs](live-ui/01-inputs.png), or the actual study and CSV in VS Code.

**Say:** “These are public synthetic inputs, organized like the community example.
The blank is deliberate. We must not infer C's compressor temperature from another
option or the separator snapshot. This is educational screening, not a coupled
NeqSim flowsheet.”

## 03 — Use the same ordinary prompt in two fresh chats

**On slide**

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Before: **production-optimization-observed**.
After: **production-optimization-observed-candidate**.
Keep the chosen model, tools, and input files fixed; start a fresh chat each time.

**Screenshot placeholder B:** actual prompt and selected agent/model in each chat.
The prompt above is the walkthrough prompt, not a native prompt export from the run.

**Say:** “The engineer doesn't enter benchmark JSON. A common adapter handles the
run ID and reads the study tables. The optional plain opening uses no NVIDIA
libraries; both measured runs have the same Relay instrumentation.”

## 04 — Four MCP tools expose the existing skill implementations

**On slide**

| Demo MCP tool | What it does |
|---|---|
| `begin_case` | Load the study and preserve the input snapshot. |
| `read_skill` | Read an installed skill's instructions when needed. |
| `screen_candidate` | Run the four screening methods for one option, if inputs are complete. |
| `submit_decision` | Save the agent's clarification or recommendation. |

Community methods: separator modelling; production network routing; compressor
operating-window check; compressor power screening.

**Say:** “The skills already exist. We wrote the MCP adapter. The shared Python
input guard blocks every screening request while required case input is missing.
That guard exists before and after. A tool request is not necessarily a calculation.”

## 05 — The baseline found the right issue, after eight avoidable requests

**On slide**

```text
Open case
  → Read four skill documents
  → Screen A → blocked
  → Screen B → blocked
  → Screen C → blocked
  → Screen A again → blocked
  → Ask for option C suction temperature
```

**9 logged requests before submission. Zero calculations.**

**Screenshot placeholder C:** baseline tool timeline showing the four blocked
requests and run ID `20261202T190233-79cdf7352a`.

**Say:** “The final clarification identifies the right engineering input. The
recorded path shows unnecessary work behind that answer. We have not changed the
calculation guard, and no incomplete calculation was allowed to run.”

## 06 — Distinguish a useful answer from strict output compliance

**On slide**

| What we checked | Before | After |
|---|---|---|
| Decision/workflow checks, excluding missing-field paths | PASS | PASS |
| Missing-field path contract | FAIL | PASS |
| Tool evidence | PASS | PASS |
| Original strict verdict | FAIL | PASS |

Before names the CSV location; after uses the required internal field path.
Both submissions ask for option C's suction temperature.

**Show:** [comparison breakdown](live-ui/comparison/COMPARISON.md).

**Say:** “The baseline's FAIL was caused by a strict output contract. It wrote
`operating-points.csv: Option C suction_temperature_degC`. Reading that reference
shows it identified the right input. The grader expects an internal JSON path.
We retain the failure, and explain it. We are not claiming an engineering accuracy
rescue or silently relaxing the objective after seeing the result.”

The decision-check row is a breakdown of existing checks, not a new semantic
grader of arbitrary aliases or every claim in the final prose.

## 07 — Relay records execution; Helix tests instruction candidates

**On slide**

| Component | Contribution in this example |
|---|---|
| Relay | Record actual tool execution and outcomes. |
| Helix evaluation | Run the developer-supplied decision and evidence checks. |
| Helix genetic optimizer + Sol | Generate workflow alternatives, execute tests, and select by score. |
| Packaging script | Assemble reviewed text into the local Copilot custom-agent file. |

**Show:** [Helix loop diagram](../docs/helix-explained.svg).

**Say:** “The search ran beforehand through Copilot SDK and NVIDIA-hosted Sol.
The LLM proposes text; the genetic algorithm manages the search; Python checks
provide scores. Today we apply the frozen selected result and observe a fresh
UI run. `evaluate.py` alone does not rewrite anything. Relay does not optimize.”

Ordinary OTel and evaluation tooling can support this process too. Relay's value
is reusable execution/evidence handling; Helix supplies evaluation/search machinery.
Neither library supplies the engineering acceptance criteria automatically.

## 08 — The deliverable is changed agent guidance in Markdown

**On slide**

![Instruction sources and generated custom-agent files](instruction-change.svg)

Changed source: **`tool-workflow.md` → `optimized-workflow.md`**.
Generated destination: **`production-optimization-observed-candidate.agent.md`**.

**Screenshot placeholder D:** exact [workflow diff](../evidence/helix-optimization/workflow.diff)
beside the generated candidate file, focused on steps 2–4.

**Say:** “This is a reusable custom-agent instruction change. You can call it
prompt optimization, but we have not replaced Copilot's full system prompt. The
custom-agent body is combined with the harness's own guidance. Our SDK integration
explicitly appends it. The actual UI wire-message roles were not captured.”

The canonical community `AGENT.md`, all `SKILL.md` files, model weights, and numerical
methods were not changed by the search. The same natural-language study request
is used for both variants. [VS Code custom-agent behavior](https://code.visualstudio.com/docs/agent-customization/custom-agents).

## 09 — Explicit stopping rules explain the reduced work

**On slide**

| Selected instruction | Behavior it addresses |
|---|---|
| Inspect completeness before screening. | Recognize the missing temperature before invoking the screening tool. |
| Read only documents needed to resolve uncertainty. | Avoid four document reads when the gap is already apparent. |
| Stop unchanged blocked retries; request the missing data. | Avoid trying A/B/C and repeating A against the same case-level block. |
| With complete input, execute every required skill for every option. | Preserve the useful engineering work after clarification. |

**Say:** “The original supplement left the missing-input sequence implicit. The
selected text makes the decision order and stopping condition explicit. That is
consistent with the change we observed. One UI pair cannot isolate the causal
effect of each sentence or guarantee the same improvement on another model.”

**Apply:** from the example directory:

```bash
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

Reload VS Code, select the candidate agent, and start a fresh chat. A run label
alone does not switch instructions. No Helix optimizer runs during this chat.

## 10 — The live candidate reached clarification in one logged request

**On slide**

| Actual UI pair | Before | After |
|---|---:|---:|
| Skill-document reads | 4 | 0 |
| Blocked screening requests | 4 | 0 |
| Logged requests, excluding submission | **9** | **1** |
| Actual calculations | 0 | 0 |
| Observed elapsed seconds | 32.20 | 9.09 |

Candidate path: **open case → identify missing temperature → submit clarification**.
Native token counts and model identity: **not captured**.

**Show:** [offline UI evidence](live-ui/02-before-after.png).
**Screenshot placeholder E:** actual candidate chat with the selected agent and
run ID `20261202T215457-4f3b0b9831` visible.

**Say:** “The strongest evidence is eight fewer logged requests with the same
useful clarification. This pair was also faster, but elapsed time includes UI
orchestration and possible approval pauses. We cannot claim token or cost savings
from this UI capture. The run files do not establish identical model/settings or
the exact selected instruction text; confirm those in the UI.”

## 11 — Supply the missing input and finish the engineering task

**On slide**

After preserving the comparison, the engineer supplies **40 °C** for option C.
Run the candidate again and evaluate the new result.

Separate recorded SDK follow-up:

| Option | Screening gas power |
|---|---:|
| A | 2,018.16 kW |
| B | 2,248.43 kW |
| C | 2,463.01 kW |

**12 actual skill calculations; checks passed.**

**Show:** [completed-data SDK recording](03-completed-study.png).
**Screenshot placeholder F:** replace with a genuine completed-data UI screenshot
only after running and evaluating that follow-up; keep its run ID and surface label.

**Say:** “This separate SDK run verifies that the candidate still performs the
required work when data are complete. It is not part of our UI pair. These numbers
are screening estimates; validated NeqSim work and qualified review are required
before an operating decision. Restore the blank before repeating the demo.”

## 12 — Maintainers can release reviewed improvements through the existing workflow

**On slide**

Engineer encounters friction → approved execution evidence → regression cases
and engineering checks → candidate instructions → held-out validation → review
and Git/package release → engineers update the package.

Choose the smallest appropriate change: agent guidance, `SKILL.md`, tool behavior,
or schema. The end user does not need to run Helix for every task.

**Say:** “The practical benefit is evidence for a maintainable package change.
This example changes a demo-specific workflow supplement. Before proposing an
upstream release, test broader realistic tasks and agree which checks matter.
The field-reference mismatch is also useful feedback about our demo contract.”

**Discussion:** Which repeated orchestration problem in your current engineering
workflow would make a worthwhile regression case?

## Reference — Search objective and evidence boundaries

- The search trained on missing-well-pressure and nominal cases, using Copilot SDK
  with NVIDIA-hosted Sol. Only the workflow supplement was mutable.
- Any strict engineering/evidence failure scored zero. Passing candidates were
  ranked by fewer requests and lower cumulative input tokens, with a small extra
  term for blocked requests. Runtime was not optimized directly.
- The separate four-case, two-repetition held-out confirmation passed 8/8 for
  both variants and reduced mean requests 8.00 → 3.88. Time was 13.13 → 13.28 s;
  it showed no speedup. Do not mix those aggregates with the UI pair.
- The new report only decomposes saved verdicts. It does not change the grader,
  historical score, selected instructions, or engineering input files.
- Compass, Switchyard, and Nemotron were not used to obtain the selected candidate.

## Reference — Offline files and screenshot checklist

| Open or capture | Purpose |
|---|---|
| [PRESENTER.md](../PRESENTER.md) | Full live workflow and commands. |
| [UI comparison](live-ui/comparison/COMPARISON.md) | Counts, failure detail, run IDs and capture limits. |
| [UI evidence JSON](live-ui/evidence.json) | Decisions, evaluations, hashes, and measurements. |
| [Original supplement](../tool-workflow.md) / [selected supplement](../optimized-workflow.md) | Exact changed instruction text. |
| [Optimizer report](../evidence/helix-optimization/COMPARISON.md) | Separate search/held-out evidence. |
| [Relay](../docs/relay-explained.md) / [Helix](../docs/helix-explained.md) | Technical explanations and official reference links. |

Capture A–F above at readable zoom, showing the actual selected agent and run ID.
Use screenshots as additions, not replacements for the saved evidence. Copy the
`presentation` folder and supporting Markdown/SVG files to the presentation laptop
beforehand. Local PNGs and saved text do not require SSH, internet, or inference.
The PPTX contains editable text, diagrams, tables, screenshot placeholders, and
speaker notes. Replace the six screenshot placeholders with real UI captures as
available. The PDF is the rendered offline fallback; it does not include notes.

To rebuild from the example directory with a separate presentation dependency:

```bash
uv run --no-project --with python-pptx==1.0.2 python scripts/build_presentation.py
libreoffice --headless --convert-to pdf --outdir presentation \
  presentation/equinor-copilot-engineering-demo-draft.pptx
```

The builder reads the saved public evidence and performs no model inference.

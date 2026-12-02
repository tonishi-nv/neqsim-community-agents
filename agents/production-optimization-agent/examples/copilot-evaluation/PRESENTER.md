# Live demo: engineering study → evidence → improved instructions

Use the community-agent repository root in VS Code. Keep
`agents/production-optimization-agent/` visible in Explorer: the existing `AGENT.md`,
`agent.yaml`, `examples`, and this `examples/copilot-evaluation` folder.

The study uses a brief and editable engineering tables, following the existing
production-screening example. The demo tests orchestration of the four public
screening skills. It does not perform a rigorous NeqSim plant optimization.

For the slide-by-slide version with speaker notes and screenshot placeholders, use
[the editable PowerPoint](presentation/equinor-copilot-engineering-demo-draft.pptx),
[offline PDF](presentation/equinor-copilot-engineering-demo-draft.pdf), or
[slide manuscript](presentation/DEMO-DRAFT.md). The latest recorded
VS Code pair is in [the live UI comparison](presentation/live-ui/comparison/COMPARISON.md);
the older SDK rehearsals remain separate.

## Prepare before screen sharing

Setup and integration instructions are in [README.md](README.md). If already
installed, refresh the local exports from this example directory:

```bash
.venv-basic/bin/python scripts/configure_baseline.py
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

1. In `study/operating-points.csv`, confirm option C's suction-temperature cell is blank.
   Keep the input files unchanged until the before/after comparison is complete.
2. Run **Developer: Reload Window**. In **MCP: List Servers**, restart **engineering**.
3. Choose one available Copilot model and use it for both measured chats.
4. Open [study/STUDY.md](study/STUDY.md) with **Markdown: Open Preview to the Side**,
   and [study/operating-points.csv](study/operating-points.csv) beside it.
5. Keep this guide and expected results out of the agent's attached context. If
   needed, close the README/report editor and return to the study before each chat.

The SDK rehearsal already passed two before/after pairs and a completed-data run.
That verifies the tools and workflow without the VS Code UI; it does not guarantee
that another UI model will use exactly the same number of requests.

## 1. Show the engineer's ordinary task

Say: “I have three export-pressure options and a design basis. I want a screening
comparison and an engineering note. One temperature has not yet been supplied.”

Show the brief and input table. The files are the actual source of the calculations;
the adapter converts explicit °C units and leaves missing cells absent.

For an optional ordinary **no-NVIDIA** opening, use
**production-optimization-baseline** with **engineering-plain**, then send the
prompt below in a fresh chat. Its ordinary logs are separate from the comparison.
For a short demo, describe this path and proceed directly to the recorded baseline.

## 2. Record the original workflow

Select **production-optimization-observed**, using **engineering**, and start a
**new chat**. Paste this ordinary engineering request:

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Approve the intended engineering tool calls. The adapter handles case IDs and run
labels internally. Open the returned `runs/<run_id>/engineering-note.md` and save
that run ID as **BEFORE_RUN_ID**.

Say: “Relay was recording the tool execution. These are still the original workflow
instructions. Helix has not changed anything during this chat.”

## 3. Show what the libraries reveal and change

From this example's terminal:

```bash
.venv/bin/python scripts/evaluate.py BEFORE_RUN_ID
.venv/bin/python scripts/observability.py
```

Open the viewer address printed by the command (normally port 4318; use
`--port 4319` if occupied). Select the exact live run ID. Open the Helix report and
the tool requests. A correct clarification can coexist with blocked screening
requests. Count what actually happened; if this model was already efficient, say so.

| Library | What to show | Why it helps |
|---|---|---|
| **Relay** | `tool-trace.atif.json` / `relay-events.jsonl` and the tool timeline | Makes actual requests, inputs and outcomes inspectable beyond the final answer. It records; it does not optimize. |
| **Helix evaluator** | `report.html` / `helix/report.html` | Applies our fixed engineering and evidence checks to the actual run. It knows the criteria because we supplied them. |
| **Helix optimizer** | Prepared [optimizer report](evidence/helix-optimization/COMPARISON.md) and [workflow diff](evidence/helix-optimization/workflow.diff) | Proposed and tested workflow candidates through Copilot SDK, selecting one that preserved checks while reducing unnecessary work. |

Say: “The optimization search ran beforehand. We are reviewing and applying its
saved result now.” Open [optimized-workflow.md](optimized-workflow.md), particularly
steps 2–4:

- Check required inputs before screening; read only the documentation needed.
- If required inputs are absent, ask for them and stop unchanged blocked retries.
- If inputs are complete, still execute every required skill for every option.

The changed artifact is the **workflow Markdown supplement**, replacing
[tool-workflow.md](tool-workflow.md). The canonical `AGENT.md`, engineering skills,
inputs, input guard and grader are unchanged. Both exports share the same study
adapter. This is an agent-instruction improvement; it is not a physics improvement,
model retraining, or a claim that the original Equinor package is defective.

If asked “is this the system prompt?”, say: “We changed reusable custom-agent
instructions. The export combines the canonical agent body, this workflow
supplement, and the common study adapter. Copilot uses that guidance alongside its
own harness instructions. We did not replace Copilot's complete system prompt or
change the engineer's chat request.” The SDK runner explicitly appends the custom
guidance to its foundation instructions. Exact UI message roles were not captured.
See [VS Code custom agents](https://code.visualstudio.com/docs/agent-customization/custom-agents).

Apply it with **Terminal → Run Task… → Copilot demo: 09 - Apply candidate
instructions after evaluation**, or:

```bash
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

It writes repository-root
`.github/agents/production-optimization-observed-candidate.agent.md`.
Engineers consume that reviewed package text; they do not need an optimizer running
alongside every chat. Compass and Nemotron are optional, not used for this result.

## 4. Run the same task with the improved instructions

Reload VS Code, select **production-optimization-observed-candidate**, and start a
**fresh chat** with the same model. Send the **identical prompt from step 2** and
leave all study files unchanged. Keep the new run ID as **AFTER_RUN_ID**.

```bash
.venv/bin/python scripts/evaluate.py AFTER_RUN_ID
.venv/bin/python scripts/compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID
```

Open the printed `COMPARISON.md` in Markdown preview. Show correctness first, then
requests and blocked requests. A blocked request is not an executed calculation.
Native model/token counts may be unavailable for UI runs unless native telemetry
was captured; missing means “not captured”, not zero.

The report now separates decision/workflow checks, the missing-field path
contract, tool evidence, and the original strict verdict. It does not relax the
grader or change optimizer fitness.

### Actual VS Code pair recorded on 2 December

Before: `20261202T190233-79cdf7352a`; after: `20261202T215457-4f3b0b9831`.

| Result | Before | After |
|---|---:|---:|
| Decision/workflow checks excluding missing-field paths | PASS | PASS |
| Missing-input field-path contract | FAIL | PASS |
| Tool-evidence checks | PASS | PASS |
| Original strict verdict | FAIL | PASS |
| Skill documents read | 4 | 0 |
| Blocked screening requests | 4 | 0 |
| Logged requests, excluding submission | 9 | 1 |
| Actual calculations | 0 | 0 |
| Elapsed seconds | 32.20 | 9.09 |

Both submissions ask for option C's suction temperature. The baseline uses the
human-readable `operating-points.csv: Option C suction_temperature_degC`, while the
strict contract requires the internal field path. Reading the saved submission
confirms the baseline named the right engineering input; the automated grader
does not accept that alias. Present this as an **output-format mismatch**, not an
engineering misunderstanding. The strict failure remains in the evidence.

Say: “Both answers recognized the missing temperature. The candidate avoided four
document reads and four blocked screenings. Its behavior matches the explicit
completeness-first instructions we applied.” This is an observed association from
one UI pair, not proof that every model will improve. Native model identity, token
usage, and exact instruction snapshots were not captured; confirm the selected UI
model and agents. Do not label these UI numbers as Sol measurements or mix them
with the SDK averages below.

The explanation to show in the diff: the original text leaves input validation
implicit; the candidate checks completeness before tool selection, stops unchanged
blocked retries, and loads documents only when needed. The shared Python guard
already prevented incomplete calculations in both variants.

### Separate SDK rehearsal reference

The two recorded SDK pairs each showed:

| Result | Before | After |
|---|---:|---:|
| Engineering/evidence checks | PASS | PASS |
| Logged requests, excluding submission | 8 | 1 |
| Blocked screening requests | 3 | 0 |
| Actual skill calculations while data missing | 0 | 0 |

The agent asked for the correct temperature both times. The gain was avoiding
unnecessary work. Use your actual UI results when presenting the live comparison.

## 5. Finish the engineering task

After saving the comparison, supply the missing input. For this public synthetic
study enter `40` in option C's `suction_temperature_degC` cell and save the CSV.
Start a fresh candidate chat and send the same request. Inspect the note and evaluate
the returned run. The verified SDK follow-up executed 12 skill methods and ranked
A / B / C at approximately 2,018 / 2,248 / 2,463 kW. These are screening values;
qualified review and validated NeqSim follow-up remain necessary.

This separate run demonstrates that the improved instructions still calculate when
data are complete. Restore the blank cell before repeating the original demo.

## Fallback if the live service is unavailable

The [presentation draft](presentation/DEMO-DRAFT.md) contains the whole speaking
sequence. For the actual UI pair, open the new offline evidence pages or PNGs:

1. [Study inputs](presentation/live-ui/01-inputs.png)
2. [UI-run verdict breakdown and counts](presentation/live-ui/02-before-after.png)
3. [Instruction change and library roles](presentation/live-ui/04-integration.png)

These are rendered from saved tool evidence, **not screenshots of Copilot Chat**.
Use the draft's placeholders for actual UI screenshots. The complete-data result
below remains a separate SDK recording; no completed-data UI run is claimed.

Open these PNGs directly in VS Code; no server or inference is needed:

1. [Study inputs and actual prompt](presentation/01-inputs.png)
2. [Actual before/after results](presentation/02-before-after.png)
3. [Completed study after supplying temperature](presentation/03-completed-study.png)
4. [What the NVIDIA integration changes](presentation/04-integration.png)

Say explicitly: “These are recorded Copilot SDK rehearsals using NVIDIA-hosted Sol,
not captures of the VS Code UI.” The corresponding HTML pages, engineering notes,
[all-pairs report](presentation/COMPARISON.md), and [evidence hashes](presentation/evidence.json)
are saved alongside them. No failed live run should be relabeled as one of these.

## Practical takeaway for developers

Gather approved traces from real engineering sessions, turn recurring problems into
regression cases, define domain checks, and evaluate candidate instruction changes
on separate cases. Review and version improvements in the appropriate agent or
skill package. Relay standardizes evidence capture; Helix supplies evaluation and
search machinery. Domain criteria and package acceptance remain the maintainers'
responsibility. Adapt this example's specific MCP contract before publishing a
general instruction change. No package is published by this demo.

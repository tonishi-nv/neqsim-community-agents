# Live demo run sheet

Use the repository root in VS Code. Allow about 15 minutes, with setup completed
using [README.md](README.md). Commands below run from this example directory.
For an offline walkthrough, use the [PowerPoint](presentation/equinor-copilot-engineering-demo-draft.pptx)
or [PDF](presentation/equinor-copilot-engineering-demo-draft.pdf).

## Prepare

- Confirm C's suction-temperature cell is blank in `study/operating-points.csv`.
- Reload VS Code and restart **engineering** through **MCP: List Servers**.
- Choose one Copilot model for both chats. Keep all inputs unchanged between them.
- Open the study and CSV beside Copilot; keep reports and this guide out of chat context.
- Keep `AGENT.md`, `agent.yaml` and `examples/` visible in Explorer.

The optional no-NVIDIA opening uses **production-optimization-baseline** and
**engineering-plain**. For the measured comparison, both chats use Relay.

## 1. Show the study and run the baseline

Explain: “Three export-pressure options, one missing temperature. We want a
screening comparison and a short engineering note.” These are synthetic inputs
and independent screening methods, not a coupled plant simulation.

Select **production-optimization-observed** and start a fresh chat:

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Approve the intended tool calls. Save the returned ID as `BEFORE_RUN_ID` and open
`runs/<run_id>/engineering-note.md`.

Explain: “Relay recorded the tool execution. These are still the baseline
instructions; Helix has not changed them during this chat.”

## 2. Inspect the route to the answer

```bash
.venv/bin/python scripts/evaluate.py BEFORE_RUN_ID
.venv/bin/python scripts/observability.py
```

Open **http://127.0.0.1:4318/** and select the exact run. Use `--port 4319` if needed.
Show the answer, tool timeline and Helix report. A failed check still produces a
report; inspect its reason. A blocked tool request is not a calculation.

Explain: “Relay supplies execution evidence. Helix runs our deterministic checks.
The final answer can be useful while the route to it contains unnecessary work.”

If your model already avoids blocked requests, show that result honestly. Use the
recorded pair below to explain what happened in the earlier experiment.

## 3. Show and apply the instruction change

Open [the workflow diff](evidence/helix-optimization/workflow.diff) and
[optimized-workflow.md](optimized-workflow.md). Focus on completeness first,
selective document reads, and stopping unchanged blocked retries. Complete cases
still require all calculations.

Explain: “The search ran beforehand through Copilot SDK and NVIDIA-hosted Sol.
An LLM proposed text; Helix tested and selected it. We are applying that saved
result now.”

```bash
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

Show the generated repository-root file:
`.github/agents/production-optimization-observed-candidate.agent.md`.
It combines the canonical agent, selected workflow and common study adapter.
This changes custom-agent guidance, not Copilot's entire system prompt. The
original `AGENT.md`, skills, input guard and grader are unchanged.

## 4. Run the candidate and compare

Reload VS Code. Select **production-optimization-observed-candidate** and start a
fresh chat with the same model and exact prompt from step 1. Save `AFTER_RUN_ID`.

```bash
.venv/bin/python scripts/evaluate.py AFTER_RUN_ID
.venv/bin/python scripts/compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID
```

Open the printed `COMPARISON.md`. Show correctness, requests and actual calculations.
Use the numbers from your live pair; native metrics may say “not captured”.

The [recorded UI pair](presentation/live-ui/comparison/COMPARISON.md) had **9 → 1
requests** before submission and **4 → 0 blocked screenings**. Both answers named
C's missing temperature. The baseline's strict FAIL was a field-path format
mismatch; the candidate passed. Neither performed calculations with incomplete data.
One pair, without captured backend-model identity or tokens, is not a general
performance result.

## 5. Supply the missing input

After saving the comparison, set C's suction temperature to `40` °C. Start a fresh
candidate chat with the same prompt and evaluate the result. The separate SDK
follow-up executed 12 methods and ranked A/B/C at about 2,018/2,248/2,463 kW.
Restore the blank afterward.

Explain: “Maintainers can turn recurring failures into tests, evaluate instruction
changes and release reviewed Markdown through Git. Engineers keep using the agent
and skills. They do not need to operate the optimizer.”

## Offline fallback

The deck includes speaker notes and six placeholders for your own UI screenshots.
These saved pages are rendered evidence, not Copilot Chat screenshots:

- [UI inputs](presentation/live-ui/01-inputs.png)
- [UI verdicts and counts](presentation/live-ui/02-before-after.png)
- [Instruction change and library roles](presentation/live-ui/04-integration.png)
- [Completed-data SDK follow-up](presentation/03-completed-study.png)

Label the last page as a separate SDK rehearsal. The [slide manuscript](presentation/DEMO-DRAFT.md)
contains the supporting explanation and source links.

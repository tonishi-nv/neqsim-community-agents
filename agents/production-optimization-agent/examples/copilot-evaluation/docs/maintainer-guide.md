# Maintainer guide

Run commands from the example directory after the [README setup](../README.md).
The UI walkthrough uses the prepared candidate; the commands here reproduce the
search, automate runs, or add telemetry. Keep credentials and raw traces local.

## Reproduce the instruction search

Create a private env file containing `INFERENCE_KEY` for NVIDIA's inference endpoint.
The verified model is `openai/openai/gpt-6.2-sol`; both the prompt writer and Copilot
SDK task agent use it. This run makes inference calls.

```bash
.venv/bin/python scripts/optimize_workflow.py \
  --env-file /path/to/private.env --output optimization/my-experiment
.venv/bin/python scripts/report_optimization.py optimization/my-experiment \
  --output-dir reports/my-experiment
```

The default budget is 2 baseline discovery executions, 12 training executions,
16 held-out executions, and prompt-mutation calls. Six trial evaluations include
the original seed and an elite reevaluation; they are not six distinct rewrites.
Use a new output directory each time. The optimizer starts controlled training
runs; it does not automatically consume a previous UI run.

Review the report, failures and `candidate-workflow.md`. To retest the frozen
candidate without another search:

```bash
.venv/bin/python scripts/optimize_workflow.py \
  --env-file /path/to/private.env --confirm-from optimization/my-experiment \
  --output optimization/my-confirmation
```

Then package the reviewed result:

```bash
.venv/bin/python scripts/configure_integration.py --candidate \
  --workflow optimization/my-experiment/candidate-workflow.md
```

Reload VS Code and select the candidate custom agent in a fresh chat.
[Helix explained](helix-explained.md) covers the genetic algorithm, objective,
train/test split and saved provenance. The [discovery record](DISCOVERY.md) includes
rejected approaches. A fixed seed does not make hosted LLM executions identical.

## Rehearse through Copilot SDK

This uses the same study adapter and tools without the VS Code UI:

```bash
.venv/bin/python scripts/run_copilot.py --provider nvidia \
  --model openai/openai/gpt-6.2-sol --env-file /path/to/private.env \
  --case export-compression-review --variant both --workflow optimized-workflow.md
```

SDK and UI sessions can differ in model, context, permissions and runtime. Keep
those results separate. Setup installs the current upstream skills; each run
records source hashes, and evaluation rejects changed installed sources. A later
upstream package or model version may produce different results.

## Native Copilot telemetry

Relay records the engineering boundary without a running viewer. Native Copilot
telemetry can capture the wider model/agent loop. Follow the current
[VS Code monitoring documentation](https://code.visualstudio.com/docs/agents/guides/monitoring-agents)
and merge the settings for your session runtime from
[telemetry-settings.example.json](../config/telemetry-settings.example.json) into
**Preferences: Open User Settings (JSON)**. Settings vary by runtime and version.

Start `scripts/observability.py` before both chats when exporting to its local
OTLP endpoint. Enable content capture only for the public synthetic inputs. After
each run:

```bash
.venv/bin/python scripts/attach_native.py RUN_ID
```

Correlation uses captured run/session markers. Inspect the match; a case label
alone is not a distributed trace ID. Missing native metrics mean “not captured”.
Reported input tokens can include repeated or cached context; they are not billed
cost. Elapsed UI time can include approval pauses.

[Compass](https://github.com/NVIDIA-NeMo/nemo-compass) is optional. See
[compass_review.py](../scripts/compass_review.py) for its commands. The tested input
is SDK event-derived ATIF; direct VS Code OTLP import is unvalidated. Compass did
not select the prepared candidate.

## Generate an offline comparison

From your evaluated study runs:

```bash
.venv/bin/python scripts/present_study.py --pair BEFORE_RUN_ID AFTER_RUN_ID \
  --output-dir reports/my-study-presentation
```

Repeat `--pair BEFORE AFTER` to include further repetitions. Add
`--followup-run COMPLETE_RUN_ID` for a completed-data page. The report aggregates
all supplied pairs; the pages display the first pair. Use a new output directory.
This makes no inference calls. Saved presentation snapshots are historical evidence;
do not overwrite them with new measurements.

To rebuild the editable deck from its checked-in evidence and speaker notes:

```bash
uv run --no-project --with python-pptx==1.0.2 python scripts/build_presentation.py
libreoffice --headless --convert-to pdf --outdir presentation \
  presentation/equinor-copilot-engineering-demo-draft.pptx
```

Review the rendered slides after changes. The builder creates native PowerPoint
shapes and text, including screenshot placeholders. Its notes come from the
14 sections of [DEMO-DRAFT.md](../presentation/DEMO-DRAFT.md).

## Validate a change

[Local tests](../tests/README.md) cover the plain environment, input handling,
recording, evaluation and report contracts. Repository checks are documented in
[AGENTS.md](../../../../../AGENTS.md). Keep the original grader and held-out cases
fixed while comparing instruction candidates. Before sharing a general agent
change, adapt the demo-specific tool names and case-level input policy, then run
the broader agent regression suite.

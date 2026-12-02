# Production screening: improve the workflow, keep Copilot

This developer example uses the existing [Production Optimization Agent](../../AGENT.md)
and its four community skills. Engineers continue using **Copilot Chat in VS Code**.
Maintainers use **NeMo Relay** to inspect execution and **NeMo Helix** to evaluate
and optimize the instructions distributed with the agent.

For screen sharing, start with the [live presenter walkthrough](PRESENTER.md).
The main demonstration is one engineering question, two fresh recorded chats, and a before/after
report. An ordinary run without NVIDIA libraries is available as an optional opening.
The optimizer can run beforehand; do not suggest that a saved result was generated
live. See [why this example was selected](docs/DISCOVERY.md).

## Start here

For the live demo, you only need [PRESENTER.md](PRESENTER.md),
[study/STUDY.md](study/STUDY.md), the study CSVs, and the before/after workflow text.
The implementation and historical experiments are grouped below.

```text
copilot-evaluation/
  README.md                     Setup, architecture and reproduction
  PRESENTER.md                  Live walkthrough
  study/                        Engineer-facing brief and editable inputs
  tool-workflow.md               Original instructions
  optimized-workflow.md          Helix-selected instructions
  study-adapter.md               Shared input interface for both variants
  presentation/                 Compact recorded reports and offline screenshots
  evidence/                     Optimizer provenance and selected-workflow diff
  scripts/                      MCP implementation and maintainer commands
  tests/                        Optional local contract tests
  config/                       VS Code task and telemetry templates
  cases/                        Optimizer/regression fixtures
  docs/                         Validation, discovery and upstream alignment
  archive/                      Earlier hand-written candidate and recordings
```

[Script guide](scripts/README.md) distinguishes the live tools from optional SDK,
optimization and telemetry utilities. Historical files in `archive/` are not loaded
by the active demo. Local environments, installed exports, raw runs, rehearsal logs,
reports and unfinished slide drafts are ignored by Git; they are not required files
for engineers to study. On a workspace without an existing settings file, setup also
enables **Explorer: Exclude Git Ignore** so those generated files stay out of the
screen-sharing tree; existing workspace settings are preserved. The recorded snapshots retain their original provenance.

Commands below run from this example directory unless stated otherwise. Python
entry points now live under `scripts/`; regenerate the workspace configuration after
updating an existing checkout, then restart the MCP server. Start both measured chats
afresh after a code update; do not combine an old baseline with a new candidate run.

## 1. The engineering problem

An engineer reviews three export-compressor pressure options and asks for an
engineering note ranking them by gas power, subject to screening limits. Open
[study/STUDY.md](study/STUDY.md) and [operating-points.csv](study/operating-points.csv).
The brief follows the train / decision variables / objective / constraints structure
of the existing [production-screening example](../production-optimization-screening.md).
The supporting CSV tables contain the equipment basis, fluid, wells and manifolds.
These are editable engineering inputs, not files the engineer has to translate into
an internal JSON schema.

Option C's compressor suction temperature is blank. A useful agent asks for that
input, preserves the supplied values, and avoids an unsupported ranking. But a
correct final answer can hide repeated calculation requests that cannot succeed.

The small [input adapter](scripts/study_inputs.py) reads the **current** files through the
engineering MCP tool, checks explicit units, converts °C to K, and preserves blanks.
It does not read an answer fixture. Each run saves its source files and hashes;
`submit_decision` also saves a readable `engineering-note.md`. The study identifier
and run labels are handled by a [common adapter instruction](study-adapter.md) in
both agent variants, so engineers can use the ordinary prompt below.

**The improvement we test is better orchestration:** detect missing required data,
avoid repeating a blocked request, and still calculate when the input contract is
satisfied. We are not improving thermodynamics or training model weights.

Assumptions are deliberately explicit:

- Inputs are public and synthetic. The four skills are educational screening
  approximations, not a coupled plant simulation or rigorous NeqSim optimization.
- A plain-Python **case-level input guard**, shared by all variants, blocks screening
  while required inputs are missing anywhere in the case. This is demo policy,
  separate from each individual skill's required arguments. NVIDIA did not add it.
- An omitted optional argument can use its documented upstream default. Missing
  does not automatically mean invalid.
- Correctness checks require the right clarification or ranking, actual tool evidence,
  unchanged inputs, screening limitations, and qualified human review.
  Reference values come from direct calls to the same installed public skills;
  these checks validate agent behavior, not the physical accuracy of those formulas.

The [example specification](../production-optimization-agent-evaluation.md) follows
this repository's example format. No new catalog agent is introduced.

## 2. Run the ordinary workflow

Open the **community-agent repository root** in VS Code. Keep the canonical
`AGENT.md`, `agent.yaml`, and `examples` visible in Explorer during screen sharing.

Requirements: Git, Python 3.11+ with venv/pip, internet access, and working Copilot
Chat with custom agents. From the repository-root terminal:

```bash
python3 agents/production-optimization-agent/examples/copilot-evaluation/scripts/configure_workspace.py
cd agents/production-optimization-agent/examples/copilot-evaluation
bash setup.sh --plan
bash setup.sh
.venv-basic/bin/python scripts/verify_baseline.py
```

GUI: **Terminal → Run Task… → Copilot demo: 01 - Preview setup**, then **02 - Install
workspace agent and skills**. The installer refreshes canonical packages under
`~/.neqsim` and may update shell PATH configuration. It exports the upstream agent
and skills into this workspace using the upstream NeqSim CLI.

The ordinary adapter runs in `.venv-basic` through the `engineering-plain` MCP server.
`scripts/verify_baseline.py` checks that no NVIDIA integration distributions or modules are
present. Ordinary JSON application logs are still written.

For an optional no-NVIDIA opening chat:

1. Run **Developer: Reload Window** from the Command Palette.
2. Use **MCP: List Servers** to start **engineering-plain**.
3. Select **production-optimization-baseline** in Copilot Chat's agent selector.
4. Choose your usual Copilot model and start a **new chat**. Do not attach this README
   or the expected answers.
5. Open `study/STUDY.md` in Markdown preview and the operating-point CSV beside it.
   Send the prompt below and approve the intended engineering-tool calls.

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

This run uses **no Relay, Helix, or Compass**. Keep it separate from the measured
comparison. Do not run the Helix evaluator on it. For a short presentation, explain
this ordinary path and skip its chat; the following two recorded chats are sufficient.

## 3. Add NVIDIA integration and observe unchanged instructions

Ordinary practice is capture execution → inspect → evaluate → revise → compare fresh
runs. The integration below supports that practice while Copilot remains the harness.
Copilot's tool history, application logs, ordinary regression tests, and native
OpenTelemetry exports to an existing observability backend can support this work
without NVIDIA libraries. Relay adds a consistent execution/evidence format around
the tools; Helix adds reusable evaluation and candidate-search machinery. Engineers
still supply the domain criteria and review the proposed package change.

### Architecture: live execution and instruction improvement

The upper lane shows what happens during an engineer's Copilot session. The lower
lane shows the maintainer's evaluation and optimization workflow. **MCP exposes the
engineering tools; Relay records their execution; Helix runs separately to evaluate
and improve the workflow instructions.** The plain opening uses the same tool
contract without Relay or Helix.

![Architecture showing the four MCP tools, their four underlying community skills, and the separate Relay and Helix instruction-improvement workflow](architecture.svg)

[Open the full-size diagram](architecture.svg) when screen sharing.

<details>
<summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
    subgraph LIVE["Engineer: live Copilot session"]
        direction LR
        C["Copilot Chat + selected model<br/>Community AGENT.md + workflow supplement<br/>Common study adapter"]
        I["Study brief + CSV tables"]
        subgraph MCP["Engineering MCP server: four exposed tools"]
            B["begin_case: load and freeze inputs"]
            D["read_skill: return one SKILL.md"]
            S["screen_candidate: run four methods for one option"]
            U["submit_decision: save the agent's answer"]
        end
        K["Installed community Python methods<br/>Separator modelling<br/>Production network routing<br/>Compressor operating window<br/>Compressor power screening"]
        N["Saved engineering note + structured decision"]
        C <-->|"tool calls / results"| MCP
        I --> B
        S -->|"complete-input gate passes"| K
        U --> N
    end
    subgraph MAINTAIN["Maintainer: evaluate, optimize and review"]
        R["Relay: tool-boundary evidence"]
        E["Helix evaluation<br/>Fixed engineering + evidence checks"]
        O["Helix prompt optimizer<br/>Propose and test via Copilot SDK"]
        A["Review selected workflow Markdown<br/>Export candidate agent"]
        R --> E --> O --> A
    end
    MCP -.->|"record execution"| R
    N --> E
    A -.->|"fresh chat; same model and inputs; compare"| C
```

</details>

### What Copilot can call through MCP

The demo defines **four MCP tools**, implemented in [mcp_server.py](scripts/mcp_server.py).
The generated observed agents allow `engineering/*`; the ordinary agent allows
`engineering-plain/*`. Both server entries launch this local Python adapter over
**stdio**, with `--plain` selecting the no-NVIDIA path. This is a demo integration
around the existing skills, not an MCP server supplied by the upstream agent package.

| Exposed tool | Arguments Copilot supplies | What it does / returns |
|---|---|---|
| `begin_case` | `case_id`, `variant` (`baseline` or `candidate`) | Opens a fresh run. For `export-compression-review`, reads the current study brief and CSVs, converts explicit units, and freezes the inputs. Returns `run_id`, option data, objective, warning policy, available skill IDs and input-file locations. |
| `read_skill` | `run_id`, `skill_id` | Returns the original installed `SKILL.md` for one declared skill. It reads instructions; it performs no calculation. |
| `screen_candidate` | `run_id`, `candidate_id` (`A`, `B` or `C` in this study) | Checks the shared case-level input gate, then calls **all four** installed skill methods for that option using frozen inputs. Returns calculated outputs and warnings. If required data are missing anywhere in the study, returns `missing-input` with field paths and executes **zero** calculations. |
| `submit_decision` | `run_id`, `action`, `reason`, ranked/excluded option IDs, missing fields, power values, calculation basis, human-review flag and next step | Saves the agent's own clarification or recommendation in `decision.json` and, for this study, `engineering-note.md`. Returns saved-record information; it does **not** calculate an answer or return a grade. |

The [common study adapter](study-adapter.md) supplies the internal case identifier
and run label, so the engineer can use the ordinary prompt above. Changing the label
alone does not change instructions; selecting the candidate agent does.

### Which skills sit behind `screen_candidate`?

The [skill registry and execution adapter](scripts/engineering.py) load the installed public
Python packages. Each row below is **one underlying calculation**, not an additional
MCP tool exposed separately to Copilot.

| Community skill ID | Python model used by the adapter | Screening result |
|---|---|---|
| `neqsim-separator-modelling` | `separator_modelling.SeparatorModel` | Gas-load and liquid-residence indicators; separator capacity warning. |
| `neqsim-production-network-routing` | `production_network_routing.ProductionNetworkModel` | Well/manifold routing and estimated arrival pressures; network warning. |
| `neqsim-compressor-operating-window-check` | `compressor_operating_window.CompressorOperatingWindowModel` | Surge and stonewall margins; operating-window warning. |
| `neqsim-compressor-power-screening` | `compressor_power_screening.CompressorPowerModel` | Screening gas power and discharge temperature; compressor warning. |

For complete inputs, **3 options × 1 `screen_candidate` call × 4 skill methods =
12 actual calculations**. For the missing-temperature study, the shared guard blocks
all screening. Reading four skill documents or making three blocked tool requests
is not the same as executing seven calculations.

The agent chooses tool calls, interprets results and writes its recommendation.
The Python skill methods perform the numerical screening. These remain educational
approximations, not a coupled NeqSim/JVM simulation. `scripts/evaluate.py` and the Helix
optimizer are maintainer commands, not extra tools in the Copilot MCP tool list.
Relay records this boundary; optional native Copilot telemetry covers the wider
agent/model loop.

### NVIDIA components in this integration

For diagrams, middleware examples, alternatives, and the limits of the demonstrated
benefits, see [NeMo Relay explained](docs/relay-explained.md).
For the LLM's role, genetic search, scoring, and how the selected prompt becomes a
VS Code candidate agent, see [NeMo Helix explained](docs/helix-explained.md).
For a slide-by-slide walkthrough using the recorded VS Code results, see the
[editable PowerPoint draft](presentation/equinor-copilot-engineering-demo-draft.pptx),
[offline PDF](presentation/equinor-copilot-engineering-demo-draft.pdf), and
[slide manuscript](presentation/DEMO-DRAFT.md). The updated
[UI comparison](presentation/live-ui/comparison/COMPARISON.md) separates decision
checks from strict field-reference compliance; its [interpretation](presentation/live-ui/README.md)
explains why the original FAIL is not an engineering misunderstanding.

| Component | What it contributes here | Documentation |
|---|---|---|
| **NeMo Relay** | Captures real tool inputs, outputs, and lifecycle events at the engineering boundary. | [Relay overview](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview) |
| **NeMo Helix evaluation SDK** | Runs our fixed engineering and trace checks on actual submissions. Domain criteria come from the example, not built-in engineering knowledge. | [Agent evaluation](https://docs.nvidia.com/nemo-helix/v0.9/documentation/evaluate-models/agent-eval/) |
| **NeMo Helix prompt optimizer** | Generates workflow variants, tests them through Copilot SDK, and selects by a correctness-gated efficiency score. | [Optimization overview](https://docs.nvidia.com/nemo-helix/v0.9/documentation/agents/optimize-agents) |
| **Native OpenTelemetry**, optional | Records model/agent/tool activity beyond the engineering wrapper; complements Relay. | [Copilot monitoring](https://code.visualstudio.com/docs/agents/guides/monitoring-agents) |
| **NeMo Compass**, optional | Can suggest recurring patterns from compatible trajectories. Findings need review; it did not select this candidate. | [Compass](https://github.com/NVIDIA-NeMo/nemo-compass) |

From the example directory:

```bash
bash install_integration.sh
```

GUI: **04 - Install NVIDIA integration**. This uses the separate `.venv` environment.
Reload VS Code, stop **engineering-plain**, and start/restart **engineering** through
**MCP: List Servers**. Select **production-optimization-observed**, keep the same
model, and start a **fresh chat**. Send the **same baseline prompt above**.

Open the saved `runs/<run_id>/engineering-note.md`. Keep the ID from its path or
the tool response as **BEFORE_RUN_ID**. State this distinction during the demo:
**Relay is recording now; the instructions are unchanged. Helix evaluation happens
next.** Both runs used in the final comparison will have recording enabled.

## 4. Inspect, evaluate, and improve

### Inspect the actual run

```bash
.venv/bin/python scripts/evaluate.py BEFORE_RUN_ID
.venv/bin/python scripts/observability.py
```

GUI: **06 - Evaluate latest submitted run**, then **05 - Start trace collector and
evidence viewer**. Use the explicit ID when another run has happened.

Open **http://127.0.0.1:4318/** and select the run. If that port is already occupied,
use `scripts/observability.py --port 4319` and open that port. Show:

1. The actual clarification in `engineering-note.md` and its structured `decision.json`.
   The frozen `input-*.csv` files show exactly what was supplied.
2. `screen_candidate` requests returning `missing-input` in `tool-calls.jsonl`.
3. Helix's engineering and trace checks in `report.html` / `helix/report.html`.
4. Relay evidence in `relay-events.jsonl` and `tool-trace.atif.json`.

A PASS and unnecessary requests can coexist. A blocked request is **not an executed
skill calculation**. No skill calculations should execute for this incomplete case.
If your model already avoids unnecessary requests, retain that result; the demo
must not manufacture a failure.

The viewer contains earlier experiments too. Use the exact run ID returned by your
chat; do not present an older SDK trace as the trace of your live UI session.

### What the NVIDIA libraries changed—and what they did not

| Step | Library action in this example | Concrete value |
|---|---|---|
| Record | **Relay** captures the engineering tool's actual inputs, outputs and lifecycle events. | Makes the three blocked requests visible even though the final clarification is correct. It does not improve the instructions by itself. |
| Evaluate | **Helix evaluation** runs our fixed engineering and execution-evidence checks. | Confirms correct clarification, preserved inputs and actual calculations when data are complete. A PASS alone does not mean the workflow is efficient. |
| Optimize | **Helix prompt optimizer** proposes workflow text and runs candidate trials through Copilot SDK. | Selects instructions that preserve those checks while reducing unnecessary requests and reported input tokens. The evaluator supplies the domain criteria. |
| Apply | A maintainer reviews the selected Markdown and exports a candidate Copilot agent. | Engineers receive improved instructions through the familiar agent/package workflow; they do not need to run an optimizer. |

The observed pattern was **correct answer, wasteful route**. Before, the agent read
four skill documents and attempted three screenings despite missing required input.
After, it inspected the returned inputs and asked for the missing temperature
immediately. With complete inputs, it still executed all 12 required skill methods.

Only the workflow supplement changes: [tool-workflow.md](tool-workflow.md) →
[optimized-workflow.md](optimized-workflow.md). The [exact diff](evidence/helix-optimization/workflow.diff)
shows the selected text. The common CSV adapter, model within each pair, input files,
skill methods, input guard and evaluation criteria stay fixed. The canonical
`AGENT.md` and `SKILL.md` files have not been modified. This targets **agent
orchestration**; another evaluation could target a skill's instructions instead.
Compass and Nemotron are not part of this measured improvement.

### What Helix actually optimizes

[optimize_workflow.py](scripts/optimize_workflow.py) uses the **real Helix 0.9 genetic prompt
optimizer**, with small example adapters for NVIDIA's Responses endpoint and Copilot
SDK execution. This is a local library integration, not a built-in Copilot connector
or a deployment of the full Helix platform.

The search changes only [tool-workflow.md](tool-workflow.md), a short supplement to
the unchanged community agent. It starts from that original text, generates candidates,
evaluates six candidate trials over two training cases, and selects a candidate.
The model receives training execution evidence and evaluator feedback. Four separate
cases are reserved for testing after selection, with two fresh repetitions by default.

The score is **zero if any engineering/evidence check fails**. Otherwise it rewards
fewer MCP requests and lower cumulative reported input tokens, with a small additional
penalty for blocked requests. Elapsed time is measured, not directly optimized.
The model, cases, skill implementations,
warning policy, and grader remain fixed.

For the live presentation, review the prepared [optimization report](evidence/helix-optimization/COMPARISON.md),
[exact diff](evidence/helix-optimization/workflow.diff), and
[selected instructions](optimized-workflow.md). These are model-generated instructions
selected by Helix, not the older hand-written `archive/candidate-instructions.txt` example.
The live temperature case was held out from optimization: the search trained on
the missing-well-pressure and nominal cases. The selected instructions inspect
inputs first, load only needed skill documentation, stop unchanged blocked retries,
and retain every required calculation for complete cases.

To reproduce the optimization yourself, provide a private env file containing
`INFERENCE_KEY` for the NVIDIA endpoint:

```bash
.venv/bin/python scripts/optimize_workflow.py \
  --env-file /path/to/private.env \
  --output optimization/my-experiment

.venv/bin/python scripts/report_optimization.py optimization/my-experiment \
  --output-dir reports/my-experiment
```

This makes inference calls: two discovery runs, twelve training runs, sixteen held-out
runs, plus prompt-mutation calls. Each execution is a fresh Copilot SDK session.
The verified model is `openai/openai/gpt-6.2-sol` through NVIDIA's inference endpoint;
the optimizer uses the same model to propose instructions. Outputs and raw traces
are retained locally. Choose a new output directory on each run.

To retest an already selected workflow without another optimization search:

```bash
.venv/bin/python scripts/optimize_workflow.py \
  --env-file /path/to/private.env \
  --confirm-from optimization/my-experiment \
  --output optimization/my-confirmation
```

The prepared report uses such a fresh confirmation after fixing a run-label schema
issue shared by both variants. It preserves the earlier rejected session and the
frozen selected instructions; see [the exploration record](docs/DISCOVERY.md).

### Apply the reviewed candidate to VS Code

For the prepared, measured candidate:

```bash
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

GUI: **09 - Apply candidate instructions after evaluation**.
For your own experiment, replace `optimized-workflow.md` with
`optimization/my-experiment/candidate-workflow.md` **after reviewing its report**.

```text
Canonical agents/production-optimization-agent/AGENT.md
  + reviewed optimized-workflow.md (replaces the original tool-workflow.md supplement)
  + study-adapter.md (same CSV interface as baseline; supplies the internal run label)
  → .github/agents/production-optimization-observed-candidate.agent.md
```

The generated file is under the repository root. The original baseline export still
uses `tool-workflow.md`. No canonical `AGENT.md` or `SKILL.md` is overwritten, and no
package is published. Selecting the candidate agent applies its instructions;
`variant="candidate"` alone only labels the run.

## 5. Rerun in a fresh Copilot chat and compare

Run **Developer: Reload Window**, select **production-optimization-observed-candidate**,
keep the **same model and engineering server**, and start a **new chat**:

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Keep the ID as **AFTER_RUN_ID**, then:

```bash
.venv/bin/python scripts/evaluate.py AFTER_RUN_ID
.venv/bin/python scripts/compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID
```

GUI: **08 - Compare before and after runs**. Compare the two **recorded** runs, not
the optional no-NVIDIA opening. Open the printed `COMPARISON.md` with **Markdown:
Open Preview to the Side**. It shows pass/fail, requests, blocked requests, actual
skill calculations, available model/token counts, elapsed time, and evidence links.

The [engineering-input rehearsal report](presentation/COMPARISON.md) records two
fresh before/after pairs with the **same natural prompt and CSV files used above**.
The existing Helix-selected workflow was reused; changing the input interface did
not involve another optimizer run or hand-editing the selected candidate.

Recorded **Copilot SDK + NVIDIA-hosted Sol**, two repetitions per variant:

| Measure | Before: original workflow | After: Helix-selected workflow |
|---|---:|---:|
| Engineering + trace checks | 2/2 passed | 2/2 passed |
| Final decision | Ask for option C temperature | Ask for option C temperature |
| Logged MCP requests per run, excluding submission | 8 | 1 |
| Requests blocked for missing inputs | 3 | 0 |
| Actual skill calculations | 0 | 0 |
| Mean reported input tokens | 46,444.50 | 19,352.50 |
| Mean elapsed seconds | 24.52 | 4.87 |

The answer was already correct; the selected instructions removed unnecessary work.
Both pairs showed the same request counts. These few runs do not establish general
speed or cost savings. Tokens include repeated and possibly cached context; elapsed
time varies with runtime conditions and, in the UI, approval pauses.

A separate completed-data rehearsal supplied **40 °C for option C**, then reran the
same question. It passed and executed **12 actual skill calculations**, ranking
A / B / C at approximately **2,018 / 2,248 / 2,463 kW**. See the
[completed engineering note](presentation/completed-note.md). This proves the
candidate can continue calculating once the data are complete; it is not part of
the fixed-input before/after score.

The earlier [optimizer confirmation report](evidence/helix-optimization/COMPARISON.md)
used the benchmark JSON interface, four held-out cases and two repetitions. Both
variants passed 8/8; mean logged requests fell 8.00 → 3.88 and input tokens fell
46,689.62 → 33,717.38, while elapsed time was 13.13 → 13.28 seconds. That broader
check includes complete cases and a documented optional default, so a candidate
that refuses every task would fail. Keep that report separate from the current
CSV-interface evidence. The checks cover structured submissions and execution
evidence; maintainers still review free-form narrative, units and assumptions.

### Finish the study after the comparison

After saving both runs, enter the engineer-approved temperature in option C's
`suction_temperature_degC` cell. For this public synthetic demonstration use `40`.
Start a **fresh candidate chat**, send the same prompt and inspect the saved note
and evaluation. The input adapter reads the changed CSV and the tools calculate.
Do not change the sheet between the measured before/after chats. Restore the blank
before repeating the missing-input demonstration.

### Screen-sharing fallback and reproducible report

Open the prepared PNG files directly in VS Code if the live service is unavailable:
[input and prompt](presentation/01-inputs.png),
[before/after](presentation/02-before-after.png), and
[completed study](presentation/03-completed-study.png), and
[NVIDIA contribution and instruction change](presentation/04-integration.png).
They are screenshots of actual **recorded SDK evidence**, not VS Code UI captures.
HTML versions and source evidence are in `presentation/`.

To generate presentation pages from your own evaluated study runs:

```bash
.venv/bin/python scripts/present_study.py --pair BEFORE_RUN_ID AFTER_RUN_ID \
  --output-dir reports/my-study-presentation
```

Add further `--pair BEFORE AFTER` arguments to include all repeated pairs; the pages
show the first supplied pair and the report aggregates every supplied pair. An
optional `--followup-run COMPLETE_RUN_ID` adds the completed-data page. Use a new
output directory. This command makes no inference calls.

**Copilot SDK is an automation surface, not an identical VS Code session.** The
recorded SDK results used NVIDIA-hosted Sol. Your UI model, permissions, context,
and runtime may differ. Use the same UI configuration before/after and measure the
result; no special model or Nemotron is required to demonstrate the integration.

## Optional native tracing and additional runs

Relay captures the engineering boundary without a running viewer. It does not by
itself capture Copilot's full model loop. For native UI traces, follow the monitoring
link above and merge the runtime-appropriate settings from
[telemetry-settings.example.json](config/telemetry-settings.example.json) into
**Preferences: Open User Settings (JSON)**. Start the collector before both chats;
enable content capture only for the public synthetic cases.

After each run, use `.venv/bin/python scripts/attach_native.py RUN_ID`. Correlation uses
actual run/session markers, not invented distributed parent spans. Missing native
metrics mean **not captured**, not zero. Elapsed UI time can include approval pauses;
reported input tokens include repeated context and may include cached tokens.

To verify the current input workflow without VS Code, run both variants through
Copilot SDK (this makes inference calls):

```bash
.venv/bin/python scripts/run_copilot.py --provider nvidia \
  --model openai/openai/gpt-6.2-sol --env-file /path/to/private.env \
  --case export-compression-review --variant both --workflow optimized-workflow.md
```

Optional Compass instructions are in [compass_review.py](scripts/compass_review.py). Its tested
input path is SDK event-derived ATIF; direct VS Code OTLP import is not validated.
Compass is outside the main presentation, and its suggestions require evidence review.

## How this helps Equinor's package workflow

An engineer uses the familiar agent and skills, then shares an approved problematic
trace. Maintainers turn recurring issues into regression cases, define acceptance
checks, use Helix to test instruction changes, and review results on separate cases.
A reviewed improvement can then enter the appropriate `AGENT.md` or `SKILL.md` through
the normal repository/versioning process. Here the issue is orchestration, so the
candidate targets agent workflow instructions, not the physics skills.

The prepared change still contains this demo's MCP tool names and case-level gate.
Before publishing a general agent change, adapt those details to the real tool
contract and rerun its evaluation set. This is a developer integration example,
not a turnkey rollout. End users can consume improved packages without operating
Helix or Compass themselves.

See [validation](docs/VALIDATION.md) and [upstream alignment](docs/upstream-alignment.md).
With pytest installed, local contract tests are:

```bash
.venv-basic/bin/python -m pytest tests/test_plain_baseline.py tests/test_study_inputs.py -q
.venv/bin/python -m pytest tests/test_integration.py tests/test_compare_runs.py tests/test_optimizer.py tests/test_study_inputs.py -q
```

Tests use fixtures; the optimization report uses actual model runs.
**Human review required.** Screening results do not establish operating approval.

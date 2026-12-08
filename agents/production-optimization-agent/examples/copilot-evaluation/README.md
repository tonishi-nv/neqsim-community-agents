# Improve a Copilot engineering workflow with Relay and Helix

An export-compression study uses the existing [Production Optimization Agent](../../AGENT.md)
and its four community skills. The engineer works in **Copilot Chat in VS Code**.
A maintainer records tool execution with **NeMo Relay**, evaluates it with
**NeMo Helix**, and tests a change to the agent's instructions.

The result to look for: the agent asks for missing data without repeatedly
requesting calculations that cannot run. Once the data are complete, it still
performs the required screening.

[Live presenter guide](PRESENTER.md) ·
[PowerPoint](presentation/equinor-copilot-engineering-demo-draft.pptx) ·
[Offline PDF](presentation/equinor-copilot-engineering-demo-draft.pdf)

## The engineering task

Open [study/STUDY.md](study/STUDY.md) and its CSV tables. They follow the structure
of the existing [production-screening example](../production-optimization-screening.md):
train, decision variables, objective and constraints.

| Option | Export pressure | Suction temperature |
|---|---:|---:|
| A | 90 bara | 40 °C |
| B | 100 bara | 40 °C |
| C | 110 bara | Missing |

The request is to rank the options by compressor gas power, subject to screening
limits. Option C needs clarification before the complete study can be ranked.

The inputs are **public and synthetic**. The skills provide independent screening
approximations, not a coupled NeqSim plant simulation. A shared Python input guard
blocks all screening while required data are missing anywhere in the case. This
is a demo policy, present in both variants. Documented optional defaults remain
valid. Reference checks use the same installed skills; they test agent behavior
and consistency, not the physical accuracy of the formulas.

## 1. Set up the ordinary workflow

Use the **repository root** as the VS Code workspace. The setup below requires
Linux/bash, Git, Python 3.11+ with venv/pip, internet access, and Copilot Chat with
custom agents. From the repository-root terminal:

```bash
python3 agents/production-optimization-agent/examples/copilot-evaluation/scripts/configure_workspace.py
cd agents/production-optimization-agent/examples/copilot-evaluation
bash setup.sh --plan
bash setup.sh
.venv-basic/bin/python scripts/verify_baseline.py
```

All remaining commands run from this example directory. The installer refreshes
packages under `~/.neqsim` and workspace exports; it may update shell PATH settings.
It makes no inference calls. Setup uses the upstream NeqSim installer and CLI.

For the GUI route, after `configure_workspace.py`, choose **Terminal → Run Task…**:
**Copilot demo: 01 - Preview setup**, then **02 - Install workspace agent and skills**.

To try the ordinary workflow without NVIDIA libraries:

1. Run **Developer: Reload Window** from the Command Palette.
2. Open **MCP: List Servers** and start **engineering-plain**.
3. Select **production-optimization-baseline** in Copilot Chat and start a new chat.
4. Open the study, choose your usual Copilot model, and send this prompt:

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Approve the intended tool calls. Keep reports and expected answers out of the
chat's attached context. The tool returns a run ID and saves an engineering note.

This optional opening uses `.venv-basic`, with no NVIDIA packages. For a short
demo, skip this chat. The measured comparison below uses two separate runs with
recording enabled on both.

## 2. Record the baseline with Relay

```bash
bash install_integration.sh
```

Or run task **04 - Install NVIDIA integration**. It installs the integration in a
separate `.venv`. Reload VS Code, stop **engineering-plain**, and start
**engineering** through **MCP: List Servers**.

Select **production-optimization-observed** and start a **fresh chat**. Send the
same prompt. Keep the returned run ID as `BEFORE_RUN_ID`.

**Relay records this run; the baseline instructions are unchanged.** Helix
has not evaluated or optimized anything during the chat.

![Copilot, four MCP tools, community skills, and the separate Relay/Helix improvement loop](architecture.svg)

The MCP server is a demo adapter around the installed community packages:

| Tool exposed to Copilot | Purpose |
|---|---|
| `begin_case` | Read the current study tables, convert explicit units, and freeze the inputs. |
| `read_skill` | Return an installed `SKILL.md`. No calculation. |
| `screen_candidate` | Check input completeness, then run all four skill methods for one option. |
| `submit_decision` | Save the agent's decision and `engineering-note.md`. No grading. |

The four methods are **separator modelling**, **production network routing**,
**compressor operating-window checking**, and **compressor power screening**.
Complete inputs allow 3 options × 4 methods = **12 calculations**. A blocked
request executes none. See the [tool and skill mapping](scripts/README.md).

## 3. Inspect and evaluate

Replace `BEFORE_RUN_ID` with the ID returned by your chat:

```bash
.venv/bin/python scripts/evaluate.py BEFORE_RUN_ID
.venv/bin/python scripts/observability.py
```

Open **http://127.0.0.1:4318/** and select that run. If the port is occupied, use
`--port 4319`. The viewer can be started after a chat; Relay already saved the data.

| Inspect | Saved evidence under `runs/<run_id>/` |
|---|---|
| Agent's answer and supplied inputs | `engineering-note.md`, `decision.json`, `input-*.csv` |
| Requests, including blocked screenings | `tool-calls.jsonl` |
| Relay execution evidence | `relay-events.jsonl`, `tool-trace.atif.json` |
| Helix evaluation | `report.html`, `helix/report.html` |

The evaluator uses deterministic Python checks: correct clarification or ranking,
required calculations, unchanged tool inputs, matching results, and screening
limitations. It does not use an LLM judge or rewrite instructions. A failed check
returns exit code 1 **and still writes the report**; inspect the reason.

Look beyond PASS/FAIL. A correct answer can involve unnecessary requests. If your
baseline already avoids them, keep that result—the benefit depends on the model
and session. Native model/token data require separate [Copilot telemetry](docs/maintainer-guide.md#native-copilot-telemetry).

## 4. Apply the Helix-selected instructions

The prepared search ran through **Copilot SDK + NVIDIA-hosted Sol**. An LLM proposed
workflow variants; Helix's genetic optimizer selected among them using fresh task
runs. The score requires all engineering/evidence checks to pass, then rewards
fewer requests and lower reported input-token use. Separate cases test the result.

Review the [search report](evidence/helix-optimization/COMPARISON.md),
[exact diff](evidence/helix-optimization/workflow.diff), and
[selected instructions](optimized-workflow.md). The main changes are:

- Check input completeness before screening.
- Read skill documents only when needed to resolve uncertainty.
- Ask for missing data and stop unchanged blocked retries.
- With complete data, execute every required calculation.

Apply the prepared candidate:

```bash
.venv/bin/python scripts/configure_integration.py --candidate --workflow optimized-workflow.md
```

Or run task **09 - Apply candidate instructions after evaluation**. The script
assembles this file under the repository root:

```text
Canonical AGENT.md + optimized-workflow.md + study-adapter.md
  → .github/agents/production-optimization-observed-candidate.agent.md
```

The baseline export uses `tool-workflow.md` instead. These are **custom-agent
instructions**, used alongside Copilot's own harness guidance. The canonical
`AGENT.md`, `SKILL.md` files and numerical methods remain unchanged. Selecting the
candidate agent loads the changed instructions; a run label alone does not.

For a new search rather than the prepared candidate, follow the
[maintainer guide](docs/maintainer-guide.md#reproduce-the-instruction-search).

## 5. Run the candidate and compare

Reload VS Code, select **production-optimization-observed-candidate**, and start a
**fresh chat**. Keep the same model, tools and study files. Send the exact prompt
from step 1 and keep the new ID as `AFTER_RUN_ID`.

```bash
.venv/bin/python scripts/evaluate.py AFTER_RUN_ID
.venv/bin/python scripts/compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID
```

Open the printed `COMPARISON.md` in Markdown preview. The GUI equivalent is task
**08 - Compare before and after runs**. Compare the two recorded runs, not the
optional plain opening. After any code update, make a fresh pair.

### Recorded VS Code result

The [saved UI comparison](evidence/vscode/COMPARISON.md) from
2 December 2026 shows:

| Measure | Baseline | Candidate |
|---|---:|---:|
| Decision/workflow checks, excluding field-path format | PASS | PASS |
| Missing-input field-path contract | FAIL | PASS |
| Tool-evidence checks | PASS | PASS |
| Strict overall verdict | FAIL | PASS |
| Requests before submission | 9 | 1 |
| Blocked screening requests | 4 | 0 |
| Actual calculations | 0 | 0 |
| Elapsed seconds | 32.20 | 9.09 |

Both answers identified C's missing temperature. The baseline named its CSV
location; the strict grader required an internal field path. Its failure is an
**output-format mismatch**, not a failure to identify the engineering issue.
The candidate also avoided four document reads and four blocked screenings.

This is one UI pair. Exact backend model identity, token usage and instruction
snapshots were not captured; elapsed time includes orchestration and possible
approval pauses. It does not establish general speed or cost savings. The
[SDK rehearsals](evidence/sdk-study/COMPARISON.md) and
[held-out optimizer results](evidence/helix-optimization/COMPARISON.md) are separate evidence.

### Complete the engineering task

After saving the comparison, enter `40` in option C's `suction_temperature_degC`
cell for this synthetic example. Start a fresh candidate chat with the same prompt,
then evaluate its run. The [recorded SDK follow-up](evidence/sdk-study/completed-note.md)
executed all 12 methods and ranked A/B/C at approximately 2,018/2,248/2,463 kW.
Restore the blank before repeating the missing-input demo. Screening still requires
qualified review and validated NeqSim follow-up before an operating decision.

## What the NVIDIA integration contributes

| Component | Role here | Details |
|---|---|---|
| Relay | Record tool execution and export structured evidence for inspection and evaluation. | [Explanation](docs/relay-explained.md) · [NVIDIA docs](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview) |
| Helix evaluation | Run developer-supplied engineering and evidence checks. | [NVIDIA docs](https://docs.nvidia.com/nemo-helix/v0.9/documentation/evaluate-models/agent-eval/) |
| Helix optimization | Propose, execute and select instruction candidates against a fixed objective. | [Explanation](docs/helix-explained.md) · [NVIDIA docs](https://docs.nvidia.com/nemo-helix/v0.9/documentation/agents/optimize-agents) |

Ordinary logs, OpenTelemetry and existing evaluation systems can support the same
practice. Relay offers reusable execution/evidence handling; Helix supplies the
candidate-search and evaluation machinery. The team still defines domain checks
and reviews changes. Compass and Nemotron were not used for this improvement.

In practice, maintainers could turn approved session traces into regression cases,
test changes to `AGENT.md` or `SKILL.md`, and release reviewed packages through Git.
Engineers would continue installing those packages. This demo's selected supplement
uses its particular MCP contract; adapt and retest it before proposing a general
agent change.

## Reference

- [Presenter run sheet and offline fallback](PRESENTER.md)
- [Maintainer commands: search, SDK runs, telemetry and report generation](docs/maintainer-guide.md)
- [Implementation and skill mapping](scripts/README.md) · [Tests](tests/README.md)
- [Validation record](docs/VALIDATION.md) · [Upstream conventions](docs/upstream-alignment.md)

For the live demo, use these entry points:

```text
README.md / PRESENTER.md    Setup and live run sheet
study/                     Engineering brief and CSV inputs
tool-workflow.md            Baseline workflow
optimized-workflow.md       Selected workflow
presentation/               PowerPoint, PDF and speaker notes
```

`scripts/`, `config/` and the setup files implement the demo. `tests/` and `cases/`
check it and support the instruction search. [evidence/](evidence/README.md) keeps
one copy of each recorded result and the frozen input text. `docs/` explains the
integration. Generated environments, exports and raw runs stay local and are
ignored by Git. Earlier experiments are retained in Git history.

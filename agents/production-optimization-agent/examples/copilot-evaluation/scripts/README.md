# Tools and implementation

Commands run from the [example root](../README.md), using its virtual environments.
The maintainer workflow is in [maintainer-guide.md](../docs/maintainer-guide.md).

## MCP interface

Both `engineering-plain` and `engineering` run [mcp_server.py](mcp_server.py) over
stdio. The former uses `--plain` in `.venv-basic`; the latter records with Relay in
`.venv`. These are demo wrappers around installed community skills.

| Tool | Main arguments | Result |
|---|---|---|
| `begin_case` | `case_id`, `variant` | Run ID, frozen input data and study brief. |
| `read_skill` | `run_id`, `skill_id` | Original installed `SKILL.md`. |
| `screen_candidate` | `run_id`, `candidate_id` | Four skill results for one option, or missing-input paths with no calculations. |
| `submit_decision` | `run_id`, action, reason, ranking/exclusions, missing fields, powers, basis, review flag, next step | Saved decision and engineering note; no grade. |

The common [study adapter](../study-adapter.md) supplies the internal study ID and
variant. The engineer supplies the ordinary study prompt.

## Community skills behind screening

[engineering.py](engineering.py) imports these installed classes. It does not
reimplement their numerical methods. One successful `screen_candidate` request
executes all four methods for one option.

| Community skill | Python class | Output used |
|---|---|---|
| `neqsim-separator-modelling` | `separator_modelling.SeparatorModel` | Gas load, liquid residence and capacity warning |
| `neqsim-production-network-routing` | `production_network_routing.ProductionNetworkModel` | Routing, arrival pressure and network warning |
| `neqsim-compressor-operating-window-check` | `compressor_operating_window.CompressorOperatingWindowModel` | Surge/stonewall margins and window warning |
| `neqsim-compressor-power-screening` | `compressor_power_screening.CompressorPowerModel` | Gas power, discharge temperature and compressor warning |

## Entry points

| Purpose | Files |
|---|---|
| Workspace and custom-agent exports | `configure_workspace.py`, `configure_baseline.py`, `configure_integration.py` |
| Installation checks | `check_setup.py`, `verify_baseline.py` |
| MCP tools and input parsing | `mcp_server.py`, `engineering.py`, `study_inputs.py` |
| Evaluate and compare saved runs | `evaluate.py`, `compare_runs.py` |
| Local evidence viewer / OTLP receiver | `observability.py` |
| Copilot SDK rehearsal | `run_copilot.py`, `copilot_trace.py`, `trace_adapter.py` |
| Helix search and report | `optimize_workflow.py`, `report_optimization.py` |
| Offline evidence pages and PowerPoint | `present_study.py`, `build_presentation.py` |
| Optional native telemetry / Compass | `attach_native.py`, `compass_review.py` |

Evaluation, search and reporting are maintainer commands, not MCP tools exposed
to the engineering agent. The two setup shell scripts at the example root bootstrap
the separate plain and integration environments.

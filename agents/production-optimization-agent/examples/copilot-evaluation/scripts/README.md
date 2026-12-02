# Implementation and maintainer commands

Run commands from the example root (`..` relative to this folder), using the demo
virtual environment. Engineers can use the VS Code tasks instead of reading these
implementation files. The primary walkthrough is [../README.md](../README.md).

| Purpose | Entry points / supporting modules |
|---|---|
| Configure the workspace and agent exports | `configure_workspace.py`, `configure_baseline.py`, `configure_integration.py` |
| Verify installation | `check_setup.py`, `verify_baseline.py` |
| Serve the four engineering MCP tools | `mcp_server.py`, supported by `engineering.py` and `study_inputs.py` |
| Evaluate and compare actual runs | `evaluate.py`, `compare_runs.py` |
| Inspect execution evidence | `observability.py` |
| Rehearse without the VS Code UI | `run_copilot.py`, supported by `copilot_trace.py` and `trace_adapter.py` |
| Run/review the Helix instruction search | `optimize_workflow.py`, `report_optimization.py` |
| Create offline evidence pages | `present_study.py` |
| Optional native trace correlation / Compass diagnosis | `attach_native.py`, `compass_review.py` |

These files are separated by responsibility, not alternative implementations of the
same demo. `engineering.py` adapts the installed public packages; it does not copy
their calculation methods. The no-NVIDIA and recorded paths use the same skill code.
The two setup shell scripts remain at the example root because they bootstrap the
separate plain and NVIDIA-integration environments.

Examples:

```bash
.venv/bin/python scripts/evaluate.py RUN_ID
.venv/bin/python scripts/compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID
.venv/bin/python scripts/observability.py
```

The SDK, optimizer and Compass commands are maintainer utilities. They are not
needed to start an ordinary Copilot UI session with an already installed agent.

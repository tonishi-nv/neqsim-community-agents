# Production Optimization Agent Tests

Repository-level tests validate that this agent includes required files, metadata
fields, documentation sections, examples, and prompts.

Future agent-specific tests may validate decision-variable framing, setpoint
screening categories, and operating-window guideline checks.

## Optional Copilot Evaluation Example

The [evaluation walkthrough](../examples/copilot-evaluation/README.md) uses an isolated
environment. From that example directory, run:

```bash
.venv-basic/bin/python -m pytest tests/test_plain_baseline.py tests/test_study_inputs.py -q
.venv/bin/python -m pytest tests/test_integration.py tests/test_compare_runs.py tests/test_optimizer.py tests/test_study_inputs.py -q
```

These temporary-fixture checks cover actual skill invocation, Relay evidence, Helix
checks, missing-input handling, submission schema, native trace correlation, and
comparison provenance, optimizer quality gating, and held-out input contracts.
They also verify CSV units, preservation of blank cells, frozen input snapshots and
that editing a pressure changes actual screening power. They do not establish model quality. Actual Copilot runs
are recorded separately; retain failures and evaluate both instruction variants.

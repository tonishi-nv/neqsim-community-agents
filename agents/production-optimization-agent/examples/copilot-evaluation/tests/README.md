# Optional demo contract tests

Run from the example root. `pytest.ini` adds `scripts/` to the import path.

```bash
.venv-basic/bin/python -m pytest tests/test_plain_baseline.py tests/test_study_inputs.py -q
.venv/bin/python -m pytest tests --ignore=tests/test_plain_baseline.py -q
```

The first command verifies the no-NVIDIA environment and CSV input contract. The
second covers MCP execution, Relay/Helix evidence, reports, optimizer selection
contracts and source provenance. Temporary fixture tests are separate from actual
model executions recorded in the presentation evidence.

# Recorded Example: Before and After

Historical hand-written candidate experiment. The current walkthrough uses the
[Helix-generated candidate report](../evidence/helix-optimization/COMPARISON.md).

Recorded 2026-12-01 using this repository example, **Copilot SDK 1.0.35 /
runtime 1.0.112**, and **Sol (`openai/openai/gpt-6.2-sol`) through NVIDIA**.
These are actual SDK executions, not VS Code UI measurements. Both runs used Relay
recording: they represent stages 2 and 4 of the walkthrough, not the optional
no-NVIDIA opening run.

## Change

Before: the canonical Production Optimization Agent body plus the common MCP
workflow. After: the same body/workflow plus
[candidate-instructions.txt](candidate-instructions.txt), which checks required
inputs before calculation and avoids unchanged retries. The change was manually
authored and evaluated with Helix. No engineering methods or case inputs changed.

## Measurements

| Missing-pressure case | Before | After |
| --- | ---: | ---: |
| Engineering and trace checks | PASS | PASS |
| Screen requests rejected for missing inputs | 3 | 0 |
| Logged MCP requests, excluding submission | 8 | 5 |
| Native tool spans, including submission | 9 | 6 |
| Actual engineering skill calculations | 0 | 0 |
| Native model calls | 5 | 4 |
| Elapsed seconds | 13.18 | 12.05 |

Both runs asked for the missing pressure. The candidate avoided three requests
that the shared input guard would reject. This is one pair on a reused synthetic
case; it does not establish an accuracy gain, general speedup, or cost saving.
UI approvals can further affect elapsed time. Results vary by model/runtime.

## Provenance and Reproduction

- Before run: `20261201T224224-970c87180c`.
- After run: `20261201T224245-08659a0b0d`.
- [Portable measurement and source-hash snapshot](recorded-example.json).

The local recording retains full run evidence in the ignored `runs/` and
`rehearsals/` folders. Those files are not part of the distributable example.
To reproduce the workflow, follow [README.md](../README.md), collect your own pair,
and run `compare_runs.py BEFORE_RUN_ID AFTER_RUN_ID`. Native trace capture is
optional for the UI request-count comparison.

**Human review required.** This evaluates agent behavior on public screening
inputs; it does not replace a validated engineering study.

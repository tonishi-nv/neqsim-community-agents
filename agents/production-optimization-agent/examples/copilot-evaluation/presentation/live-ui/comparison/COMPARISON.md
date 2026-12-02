# Before and after: export-compression-review

The intended comparison is original workflow versus reviewed candidate instructions. Both runs use Relay; the optional no-NVIDIA opening is separate. This report measures execution; candidate authorship and optimizer provenance belong to the linked experiment record, not to the baseline/candidate labels. See instruction-capture limits below.

| What changes | Before | After |
|---|---|---|
| Instructions | Community agent + original MCP workflow | Community agent + reviewed candidate workflow |
| Case, installed skill code, grader | Recorded baseline | Verified identical |

[Original workflow](../../../tool-workflow.md) · [Walkthrough and candidate provenance](../../../README.md)

## Decision, output contract, and evidence

These rows explain the existing evaluation. The strict verdict and optimizer score are unchanged. Passing the decision/workflow row does not establish that a noncanonical missing-field reference is semantically correct or that all narrative claims are correct.

| Check | Before | After |
|---|---|---|
| Decision/workflow checks excluding missing-field paths | PASS | PASS |
| Missing-input field-path contract | FAIL | PASS |
| Tool-evidence checks | PASS | PASS |
| All strict checks (original verdict) | FAIL | PASS |

**Before:** action `clarify`.

- Missing inputs not identified by their exact paths
- This is a strict field-reference mismatch. Review the submitted reference to decide whether it identifies the correct engineering input. The report does not convert it to an accepted path or change the verdict.

Submitted missing-field references:

```text
operating-points.csv: Option C suction_temperature_degC
```

**After:** action `clarify`.


Submitted missing-field references:

```text
candidates.C.skills.neqsim-compressor-power-screening.evaluate.suction_temperature
```

## Execution counts

| Measure | Before | After | Change |
|---|---:|---:|---:|
| Skill documents read | 4 | 0 | -4 |
| Screen requests | 4 | 0 | -4 |
| Screen requests rejected for missing inputs | 4 | 0 | -4 |
| Logged MCP requests, excluding submission | 9 | 1 | -8 |
| Native tool-call spans, including submission | not captured | not captured | unknown |
| Actual engineering skill calculations | 0 | 0 | +0 |
| Native model calls | not captured | not captured | unknown |
| Reported input tokens, summed across model calls | not captured | not captured | unknown |
| Reported output tokens, summed across model calls | not captured | not captured | unknown |
| Elapsed seconds | 32.2 | 9.09 | -23.11 |

Observed screen-request reduction: **4** (positive means fewer requests after). At least one run failed the strict evaluation; inspect the breakdown above before claiming an engineering-correctness improvement.

The server request log records begin/read/screen calls; submission is saved separately in decision.json. Native tool spans include submission and may include other harness tools. Missing native counts mean not captured, not zero. Elapsed time runs from begin_case to submission and can include approval pauses; it is not model-only latency. One pair does not establish a speedup or cost saving.

The shared guard blocks incomplete calculations in both variants. Zero calculations on incomplete-input cases is expected. Relay records the tool activity; Helix evaluates the actual decision and trace evidence. Reported input tokens include repeated context and may include cached input; they are not a billed-cost measurement.

## Evidence and comparison limits

Recorded execution surface: `vscode-copilot-mcp`.

- Before: [20261202T190233-79cdf7352a](../../../runs/20261202T190233-79cdf7352a/report.html) · [submission](../../../runs/20261202T190233-79cdf7352a/decision.json) · [request log](../../../runs/20261202T190233-79cdf7352a/tool-calls.jsonl)
- After: [20261202T215457-4f3b0b9831](../../../runs/20261202T215457-4f3b0b9831/report.html) · [submission](../../../runs/20261202T215457-4f3b0b9831/decision.json) · [request log](../../../runs/20261202T215457-4f3b0b9831/tool-calls.jsonl)

- Full runtime configuration is unavailable. Confirm the same model, tools, and settings in the UI; this report does not verify them.
- Native model identity is not available for both runs.
- Variant labels record the requested variant; for UI runs, verify that the corresponding custom agent was selected. The label does not switch instructions.

Original run artifacts are retained; evidence hashes and configurations available at report time are saved in comparison.json. No upstream package was published.

Exact instruction snapshots were not captured for this pair. For UI runs, confirm which agent exports were selected; variant labels alone do not verify their contents.

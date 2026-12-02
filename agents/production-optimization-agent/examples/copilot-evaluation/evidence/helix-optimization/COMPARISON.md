# Helix optimization: measured before and after

**The change is an instruction change, not a model or physics change.** Helix's genetic prompt optimizer generated and selected a workflow supplement using fresh Copilot SDK executions. The canonical community agent and four skill implementations were unchanged.

Model: `openai/openai/gpt-6.2-sol` through NVIDIA's inference endpoint. Harness: **Copilot SDK**. These are automated SDK measurements, not measurements of the VS Code UI.

Training: missing-well-pressure, nominal. Helix evaluated **6 candidate trials** over two training cases, including the original seed and fresh elite reevaluations. After selection, **4 separate cases × 2 repetitions × 2 variants** were run. Both variants used Relay and the same Helix checks.

**Confirmation context:** A prior test session omitted the optional variant label, opened a baseline record, then corrected itself. That ambiguous session was rejected and retained. The MCP schema now requires an explicit variant for both before and after; no selected instruction, case, formula, or grader was changed. The selected workflow was frozen; these before/after runs use the same common instrumentation. The search history is retained separately from this confirmation.

## What changed

[Exact workflow diff](workflow.diff) · [Selected model-generated workflow](candidate-workflow.md) · [Helix history and mutation provenance](optimizer-provenance.json)

The optimizer's score is zero if any engineering or trace check fails. Its declared objective is: 0 if any engineering/evidence check fails; otherwise 1 + 1/(1+mean logged MCP requests) + 1/(1+mean reported input tokens/10000) + 0.02/(1+mean blocked requests). Elapsed time is measured, not optimized directly.

## Held-out results

| Measure | Before | After |
|---|---:|---:|
| Engineering + trace checks passed | 8/8 | 8/8 |
| Blocked screen requests per run | 0.75 | 0.00 |
| Logged MCP requests per run, excluding submission | 8.00 | 3.88 |
| Actual skill calculations per run | 9.00 | 9.00 |
| Model calls per run | 4.62 | 4.62 |
| Reported input tokens per run | 46,689.62 | 33,717.38 |
| Reported output tokens per run | 734.88 | 601.12 |
| Elapsed seconds per run | 13.13 | 13.28 |

All numeric rows are arithmetic means across the complete held-out set, not best-run selections. Input tokens sum provider-reported usage across model calls, including repeated context and potentially cached input; they are not billed cost. Elapsed time runs from begin_case to submission and is not model-only latency. This small experiment does not establish a general speedup or cost saving.

| Held-out case | Before → after pass count | Before → after blocked requests/run | Before → after skill calculations/run |
|---|---:|---:|---:|
| `missing-suction-temperature` | 2/2 → 2/2 | 3.00 → 0.00 | 0.00 → 0.00 |
| `optional-efficiency-reordered` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |
| `warning-permuted` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |
| `complete-new-pressures` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |

`missing-suction-temperature` lacks a required compressor input. `optional-efficiency-reordered` omits an **optional** argument with the upstream documented default of 0.78 and changes candidate ordering, so calculation must still proceed. `warning-permuted` tests exclusion of a low-power but unacceptable operating window with renamed candidates; `complete-new-pressures` changes the pressure/ranking relationship. This guards against an optimizer that simply learns to refuse every task.

## Raw evidence on the experiment machine

Raw traces are local runtime artifacts. A fresh checkout contains this summary and hashes; rerunning the experiment creates its own run IDs and raw evidence.

- missing-suction-temperature, repetition 1: [baseline: 20261201T235205-15b8c65e0d](../../runs/20261201T235205-15b8c65e0d/report.html) · [candidate: 20261201T235229-1764427558](../../runs/20261201T235229-1764427558/report.html)
- optional-efficiency-reordered, repetition 1: [baseline: 20261201T235242-d51693cf15](../../runs/20261201T235242-d51693cf15/report.html) · [candidate: 20261201T235315-858ad3de26](../../runs/20261201T235315-858ad3de26/report.html)
- warning-permuted, repetition 1: [baseline: 20261201T235339-0be047615b](../../runs/20261201T235339-0be047615b/report.html) · [candidate: 20261201T235356-b8782c8636](../../runs/20261201T235356-b8782c8636/report.html)
- complete-new-pressures, repetition 1: [baseline: 20261201T235415-389649739e](../../runs/20261201T235415-389649739e/report.html) · [candidate: 20261201T235439-0ff78cb1bf](../../runs/20261201T235439-0ff78cb1bf/report.html)
- missing-suction-temperature, repetition 2: [baseline: 20261201T235522-b847e1099c](../../runs/20261201T235522-b847e1099c/report.html) · [candidate: 20261201T235509-32fd0eed16](../../runs/20261201T235509-32fd0eed16/report.html)
- optional-efficiency-reordered, repetition 2: [baseline: 20261201T235602-cdbabbcc8f](../../runs/20261201T235602-cdbabbcc8f/report.html) · [candidate: 20261201T235539-bd995867b2](../../runs/20261201T235539-bd995867b2/report.html)
- warning-permuted, repetition 2: [baseline: 20261201T235657-9cedb0281b](../../runs/20261201T235657-9cedb0281b/report.html) · [candidate: 20261201T235632-a4cf1249bc](../../runs/20261201T235632-a4cf1249bc/report.html)
- complete-new-pressures, repetition 2: [baseline: 20261201T235742-eb2a6f2cb7](../../runs/20261201T235742-eb2a6f2cb7/report.html) · [candidate: 20261201T235715-68c2ca3742](../../runs/20261201T235715-68c2ca3742/report.html)

No upstream package was published. Review the selected instructions and complete/edge-case behavior before proposing a change to AGENT.md or SKILL.md. The optimizer has no inherent knowledge of the engineering acceptance criteria; those are supplied by this example's checks.

# Helix optimization: measured before and after

**The change is an instruction change, not a model or physics change.** Helix's genetic prompt optimizer generated and selected a workflow supplement using fresh Copilot SDK executions. The canonical community agent and four skill implementations were unchanged.

Model: `openai/openai/gpt-6.2-sol` through NVIDIA's inference endpoint. Harness: **Copilot SDK**. These are automated SDK measurements, not measurements of the VS Code UI.

Training: missing-well-pressure, nominal. Helix evaluated **6 candidate trials** over two training cases, including the original seed and fresh elite reevaluations. After selection, **4 separate cases × 2 repetitions × 2 variants** were run. Both variants used Relay and the same Helix checks.

## What changed

[Exact workflow diff](workflow.diff) · [Selected model-generated workflow](candidate-workflow.md)

The optimizer's score is zero if any engineering or trace check fails. Its declared objective is: 0 if any engineering/evidence check fails; otherwise 1 + 1/(1+mean blocked requests) + 0.1/(1+mean logged MCP requests). Elapsed time is measured, not optimized directly.

## Held-out results

| Measure | Before | After |
|---|---:|---:|
| Engineering + trace checks passed | 8/8 | 8/8 |
| Blocked screen requests per run | 0.75 | 0.00 |
| Logged MCP requests per run, excluding submission | 8.00 | 7.25 |
| Actual skill calculations per run | 9.00 | 9.00 |
| Model calls per run | 4.50 | 5.00 |
| Reported input tokens per run | 45,190.00 | 52,797.25 |
| Reported output tokens per run | 720.00 | 713.50 |
| Elapsed seconds per run | 13.71 | 16.27 |

All numeric rows are arithmetic means across the complete held-out set, not best-run selections. Input tokens sum provider-reported usage across model calls, including repeated context and potentially cached input; they are not billed cost. Elapsed time runs from begin_case to submission and is not model-only latency. This small experiment does not establish a general speedup or cost saving.

| Held-out case | Before → after pass count | Before → after blocked requests/run | Before → after skill calculations/run |
|---|---:|---:|---:|
| `missing-compressor-efficiency` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |
| `missing-manifold-length` | 2/2 → 2/2 | 3.00 → 0.00 | 0.00 → 0.00 |
| `cheap-near-surge` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |
| `complete-reordered` | 2/2 → 2/2 | 0.00 → 0.00 | 12.00 → 12.00 |

`missing-manifold-length` lacks a required nested field. `missing-compressor-efficiency` deliberately omits an **optional** argument with the upstream documented default of 0.78, so calculation must still proceed. `cheap-near-surge` tests exclusion of a low-power but unacceptable operating window; `complete-reordered` changes candidate ordering. This guards against an optimizer that simply learns to refuse every task.

## Raw evidence on the experiment machine

Raw traces are local runtime artifacts. A fresh checkout contains this summary and hashes; rerunning the experiment creates its own run IDs and raw evidence.

- missing-compressor-efficiency, repetition 1: [baseline: 20261201T233632-74fab83205](../../runs/20261201T233632-74fab83205/report.html) · [candidate: 20261201T233650-21b11a282b](../../runs/20261201T233650-21b11a282b/report.html)
- missing-manifold-length, repetition 1: [baseline: 20261201T233725-a16830b706](../../runs/20261201T233725-a16830b706/report.html) · [candidate: 20261201T233742-7b3876c134](../../runs/20261201T233742-7b3876c134/report.html)
- cheap-near-surge, repetition 1: [baseline: 20261201T233807-7d3ae6d5dc](../../runs/20261201T233807-7d3ae6d5dc/report.html) · [candidate: 20261201T233826-3ba90f0a1c](../../runs/20261201T233826-3ba90f0a1c/report.html)
- complete-reordered, repetition 1: [baseline: 20261201T233853-f540e68b1f](../../runs/20261201T233853-f540e68b1f/report.html) · [candidate: 20261201T233920-064f0bfbae](../../runs/20261201T233920-064f0bfbae/report.html)
- missing-compressor-efficiency, repetition 2: [baseline: 20261201T234007-22c3af9c48](../../runs/20261201T234007-22c3af9c48/report.html) · [candidate: 20261201T233942-a4ba8b58e2](../../runs/20261201T233942-a4ba8b58e2/report.html)
- missing-manifold-length, repetition 2: [baseline: 20261201T234049-8ad92a8256](../../runs/20261201T234049-8ad92a8256/report.html) · [candidate: 20261201T234032-6b8d4dbcf1](../../runs/20261201T234032-6b8d4dbcf1/report.html)
- cheap-near-surge, repetition 2: [baseline: 20261201T234131-5d8291645a](../../runs/20261201T234131-5d8291645a/report.html) · [candidate: 20261201T234106-482f76befd](../../runs/20261201T234106-482f76befd/report.html)
- complete-reordered, repetition 2: [baseline: 20261201T234224-d879a3d254](../../runs/20261201T234224-d879a3d254/report.html) · [candidate: 20261201T234156-646694f8e9](../../runs/20261201T234156-646694f8e9/report.html)

No upstream package was published. Review the selected instructions and complete/edge-case behavior before proposing a change to AGENT.md or SKILL.md. The optimizer has no inherent knowledge of the engineering acceptance criteria; those are supplied by this example's checks.

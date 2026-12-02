# Demo selection and exploration record

The objective was a clear Equinor developer demonstration that keeps the existing
community-agent repository and Copilot workflow, shows measurable NVIDIA integration
value, and produces a reviewable instruction change. Exploration was bounded to
two hours; it was not a survey or benchmark of every community agent.

## Examples considered

| Candidate | Why it is relevant | Exploration result |
|---|---|---|
| [Production optimization](../../production-optimization-screening.md) | Four actual skill packages, missing-data handling, warning-based exclusion, and ranking. | Selected for the integration experiment. Actual Copilot traces exposed unnecessary requests even when the final answer was correct. |
| [Compressor anti-surge](../../../../compressor-antisurge-agent/examples/compressor-antisurge-screening-checklist.md) | A proportional recycle step can remain below the desired margin; the distinction is easy to explain. | Three real Copilot SDK probes all passed. There was no demonstrated quality failure to fix. |
| [Cooling-loop control authority](../../../../control-authority-agent/examples/cooling-loop-authority-loss.md) | Distinguishes external disturbance from lost cooling/control capacity. | Source/example review only. A credible causal diagnosis needs more care than a short automated rubric; not selected for this bounded demo. |
| [Heat-exchanger condition](../../../../heat-exchanger-condition-agent/examples/cooling-medium-cooler-condition.md) | Normalized heat-transfer performance, fouling and cleaning assumptions. | Source/example review only. Useful engineering content, but no observed agent failure justified building another integration. |
| [Subsea capacity and reuse](../../../../subsea-infrastructure-capacity-agent/examples/synthetic-host-a.md) | Distinguishes a documented free connection from an estimated or uncertain reuse option. | Source/example review only. Promising future evaluation of evidence quality; not claimed as a measured improvement here. |
| [PVT composition review](../../../../pvt-agent/examples/composition-review.md) | Missing/invalid composition and normalization checks are familiar and deterministic. | Source/example review only. No live failure or optimization result claimed. |
| [Hydrate screening](../../../../hydrate-screening-agent/examples/preliminary-risk-screen.md) and [tie-in screening](../../../../tie-in-screening-agent/examples/tie-in-screening-report.md) | Overlapping skills and delegation could support a routing study. | Shared skills do not establish routing confusion, especially when an agent is selected explicitly. The lightweight hydrate helper is an educational placeholder, so it must not be presented as a rigorous NeqSim reference calculation. |

Agent examples were reviewed at community-agent checkout `0fb1596`. Anti-surge
probes used community-skills checkout
`835c7d70d7d9aadb2959e61f6e5d0a29354f7ce1`, not an assumed latest version.

## Actual alternative-demo probes

All three used the original anti-surge agent instructions, original SKILL.md, and
the real public Python `AntiSurgeRecycleModel.plan` method through Copilot SDK
1.0.35, using NVIDIA-hosted `openai/openai/gpt-6.2-sol`.

| Inlet / surge flow, m³/h | Required margin | Correct extra recycle after the helper's step | Result |
|---|---:|---:|---|
| 4,200 / 5,000 | 10% | 900 m³/h | PASS |
| 5,300 / 5,000 | 10% | 199.9947 m³/h | PASS |
| 6,200 / 5,000 | 10% | 0 m³/h | PASS |

[Portable probe evidence](../archive/discovery-probes.json) preserves the actual submissions.
These checks use an explicitly algebraic screening target, not design qualification.
The successful baselines were retained rather than turned into artificial failures.

## Why the selected experiment is useful

The production example tests a maintainable artifact: **the agent's workflow
instructions**. The calculation code already returns the required engineering
evidence. The improvement opportunity is deciding when to request calculations,
when documentation is needed, and when repeating an unchanged request cannot help.

The first Helix search focused on blocked requests. Its training evidence showed a
tradeoff: removing those requests could add model turns and context on complete
cases. That narrow objective was insufficient for an overall efficiency claim.
The [complete first-search report](../evidence/blocked-request-search/COMPARISON.md)
preserves that tradeoff: all eight before and eight after runs passed, but mean
reported input tokens rose from 45,190 to 52,797.25. Its raw runs were retained locally
in `optimization/helix-discovery-03`.

The next search therefore evaluates **correctness first, then total MCP requests
and reported input tokens**, with a small additional blocked-request penalty.
New test fixtures were reserved before this search so the revised candidate would
not be selected against the first experiment's test results. The main
[report](../evidence/helix-optimization/COMPARISON.md) includes the full final test matrix,
not a best-run pair.

The test cases are related synthetic perturbations, not a broad engineering
benchmark. A result from this bounded demonstration is a reason to run a larger,
domain-reviewed evaluation at Equinor, not evidence of universal performance gains.

## Measurement-contract issue found during confirmation

The broader search's initial test session
`demo-babc418a6bd443b79cfe055b0d11a43d` opened a case without the optional `variant`
argument. The server defaulted it to baseline. Copilot then opened a second case
with the requested candidate label and submitted a correct structured ranking.
The batch rejected the session because it had two run IDs, including an abandoned
record. It was not silently counted as a clean success or discarded.

The shared `begin_case` schema now requires an explicit variant in **both** baseline
and candidate runs. A schema regression test covers this. The selected model-generated
workflow, case data, skill methods and engineering grader were frozen. The complete
comparison was rerun under the same corrected schema for both variants; its report
records this confirmation context. The interrupted search/test artifacts remain in
`optimization/helix-total-work-01` and `rehearsals/demo-babc418a6bd443b79cfe055b0d11a43d`.

A narrative audit of that interrupted session also found a limitation in the rubric:
it described the separator's dimensionless residence indicator as minutes. The fixed
checks score structured decisions and trace evidence, not every free-form unit claim.
The final confirmation narratives were inspected separately; no such unit claim was
found there. This does not establish comprehensive narrative accuracy. A larger
engineering evaluation should add explicit unit/assumption checks instead of relying
only on the current structured-output score.

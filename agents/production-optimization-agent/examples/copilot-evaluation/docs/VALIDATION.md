# Validation record

Reviewed 8 December 2026. This review simplified documentation, diagrams and
presentation wording, and restricted setup to the workspace installation supported
by the skill loader. It did not rerun model experiments or change the recorded
inputs, selected workflow, engineering methods or grader.

## Local checks

- Plain environment and study inputs: **7 tests passed**.
- Integration, evaluation, comparison and optimizer contracts: **34 tests passed**.
- Repository suite: **38 tests and 2,033 subtests passed**.
- Ruff/Black hooks, setup preview, installed-package checks and repository maps passed.
- Manifest validation passed with one existing warning: `tie-in-screening-agent`
  mentions `neqsim-tie-in-pid-sketch` without declaring it in its skill lists.
- The 14-slide PowerPoint/PDF and simplified SVG were rendered and visually checked.
- Shared-document links and public artifacts were checked. Raw-run links require
  local recordings; the frozen UI study snapshot retains its original relative
  links, as explained in its evidence README.

Commands are in [tests/README.md](../tests/README.md). These tests use temporary
fixtures; they are not new model-performance evidence. Copilot sign-in, model
selection and custom-agent discovery still need a live UI check.

## Recorded experiments

| Evidence | Runtime / scope | Result |
|---|---|---|
| [Held-out confirmation](../evidence/helix-optimization/COMPARISON.md) | Copilot SDK + NVIDIA-hosted Sol; 4 cases × 2 repetitions per variant | Both 8/8 passed; mean requests 8.00 → 3.88; time 13.13 → 13.28 s |
| [Engineering-study rehearsal](../presentation/COMPARISON.md) | Same SDK/model; 2 CSV-study pairs | Both 2/2 passed; requests 8 → 1; blocked screenings 3 → 0 |
| [VS Code pair](../presentation/live-ui/comparison/COMPARISON.md) | Actual UI tool records; backend model and tokens not captured | Requests 9 → 1; blocked screenings 4 → 0; strict FAIL → PASS due to field-path format |
| [Completed study](../presentation/completed-note.md) | Separate SDK follow-up after supplying C's temperature | Passed; all 12 skill methods executed |

Both UI answers identified the missing temperature. Its strict baseline failure
was an output-format mismatch. The [UI evidence note](../presentation/live-ui/README.md)
explains the verdict and capture limits. The reports retain the original failure;
no grader relaxation was used.

The search used Copilot SDK 1.0.35, Copilot runtime 1.0.112, NVIDIA-hosted
`openai/openai/gpt-6.2-sol`, Relay 0.9.4 and Helix 0.9.0. The selected
`optimized-workflow.md` is byte-identical to the frozen optimizer artifact.
[Discovery notes](DISCOVERY.md) retain earlier rejected approaches.

## Interpretation

The checks compare structured submissions and recorded execution against direct
calls to the same installed community skills. They validate workflow consistency,
not physical-model accuracy or every statement in the final prose. These small
experiments do not establish general latency or cost gains.

Generated baseline/candidate exports are local. The canonical `AGENT.md`, manifest
and skill implementations were not changed, and no upstream package was published.
Raw traces remain local; the committed evidence, notes, hashes and rendered pages
support offline inspection.

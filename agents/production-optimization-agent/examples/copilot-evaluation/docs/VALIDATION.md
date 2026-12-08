# Validation record

Reviewed 8 December 2026. This review simplified documentation, diagrams and
presentation wording, restricted setup to the supported workspace installation,
and reduced the demo from 125 to 80 tracked files. Duplicate visual exports and
retired experiments were removed; input snapshots were consolidated with their
original hashes, and final results were grouped under `evidence/`. It did not rerun model experiments or change the recorded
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
  local recordings. Exact frozen input text is consolidated in
  `evidence/input-snapshots.json`.

Commands are in [tests/README.md](../tests/README.md). These tests use temporary
fixtures; they are not new model-performance evidence. Copilot sign-in, model
selection and custom-agent discovery still need a live UI check.

## Recorded experiments

| Evidence | Runtime / scope | Result |
|---|---|---|
| [Held-out confirmation](../evidence/helix-optimization/COMPARISON.md) | Copilot SDK + NVIDIA-hosted Sol; 4 cases × 2 repetitions per variant | Both 8/8 passed; mean requests 8.00 → 3.88; time 13.13 → 13.28 s |
| [Engineering-study rehearsal](../evidence/sdk-study/COMPARISON.md) | Same SDK/model; 2 CSV-study pairs | Both 2/2 passed; requests 8 → 1; blocked screenings 3 → 0 |
| [VS Code pair](../evidence/vscode/COMPARISON.md) | Actual UI tool records; backend model and tokens not captured | Requests 9 → 1; blocked screenings 4 → 0; strict FAIL → PASS due to field-path format |
| [Completed study](../evidence/sdk-study/completed-note.md) | Separate SDK follow-up after supplying C's temperature | Passed; all 12 skill methods executed |

Both UI answers identified the missing temperature. Its strict baseline failure
was an output-format mismatch. The [UI evidence note](../evidence/vscode/README.md)
explains the verdict and capture limits. The reports retain the original failure;
no grader relaxation was used.

The search used Copilot SDK 1.0.35, Copilot runtime 1.0.112, NVIDIA-hosted
`openai/openai/gpt-6.2-sol`, Relay 0.9.4 and Helix 0.9.0. The selected
`optimized-workflow.md` is byte-identical to the frozen optimizer artifact.
[The evidence guide](../evidence/README.md) links earlier rejected approaches in Git history.

## Interpretation

The checks compare structured submissions and recorded execution against direct
calls to the same installed community skills. They validate workflow consistency,
not physical-model accuracy or every statement in the final prose. These small
experiments do not establish general latency or cost gains.

Generated baseline/candidate exports are local. The canonical `AGENT.md`, manifest
and skill implementations were not changed, and no upstream package was published.
Raw traces remain local; the committed evidence, input snapshots and deck support
offline inspection.

# Local Verification

Verified 2026-12-01 against community-agent checkout `0fb1596`.

- Repository tests: 38 passed, including 2,033 subtests.
- Optional integration/report checks: 14 passed using temporary test fixtures.
- Ruff and Black repository hooks passed for the example code.
- Agent manifest validation passed. An existing unrelated warning remains:
  `tie-in-screening-agent` mentions `neqsim-tie-in-pid-sketch` without declaring it.
- Agent-skill and orchestration maps remain current; no catalog/schema changes.
- A fresh real Sol/Copilot SDK baseline/candidate pair passed; see
  [recorded-example.md](../archive/recorded-example.md). This is separate from fixture tests.
- Repository-root MCP paths, generated agent exports, task paths, and local
  documentation links were checked. Live VS Code discovery/sign-in remain a UI check.

The optional virtual environment exposed an existing source-validator assumption:
recursive example scans included downloaded third-party Python files, some with
non-UTF-8 encodings. Validation now skips detected virtual environments
(`pyvenv.cfg`) and nested dependency checkouts (`.git`), while a regression test
proves that hardcoded paths in authored example files are still rejected.

No changes to the canonical AGENT.md, agent.yaml, or engineering skill methods
were made by this example. Generated baseline/candidate exports remain local.
No commit, pull request, or upstream publication was performed.

## Staged workflow update (2026-12-02)

The short presentation uses two recorded chats: before and after instruction change.
A separate optional ordinary run uses `.venv-basic` and `engineering-plain` with
no NVIDIA integration packages installed or imported. Two plain-environment checks
and 16 instrumented/report checks passed; tool results match across recording modes.
Plain runs are explicitly marked and rejected as input to the instrumented comparison.
The reviewed addition is applied with `configure_integration.py --candidate`.
Existing recorded runs remain unchanged and belong to the instrumented comparison,
not the new no-NVIDIA opening. Repository tests (38 plus 2,033 subtests), manifest
and map checks, and Ruff/Black hooks passed; the previously noted warning remains.

## Helix optimization exploration and final confirmation (2026-12-02)

The current [walkthrough](../README.md) uses a **Helix-generated workflow**, saved as
`optimized-workflow.md`; the earlier manually authored candidate is historical.
Default candidate exports now use the measured Helix artifact. The live prompt is
`missing-suction-temperature`, held out from the optimization training cases.

- Reviewed seven agent/example themes; three real anti-surge probes passed without
  an instruction change. [Discovery evidence](DISCOVERY.md) records why they were
  not presented as a failure case.
- Connected Helix 0.9.0's actual genetic prompt optimizer to NVIDIA Responses
  inference and fresh Copilot SDK sessions through explicit example adapters.
- Ran six candidate trials on two training cases, then evaluated a frozen candidate
  on four held-out case variants with two repetitions per baseline/candidate.
- Both final variants passed all eight engineering/trace checks. Mean logged MCP
  requests fell from 8.00 to 3.875; reported input tokens fell from 46,689.625 to
  33,717.375. Actual skill calculations were unchanged. Mean elapsed time was
  13.13 versus 13.28 seconds; no latency improvement is claimed.
- Retained the first narrower-objective search, whose token use increased, and an
  interrupted later test that opened two case records after omitting the optional
  run label. The shared schema now requires the label; the final comparison reran
  both variants under that same schema with the candidate unchanged.
- Saved the complete [confirmation report](../evidence/helix-optimization/COMPARISON.md),
  exact workflow diff, mutation provenance, Helix history, and evidence hashes.
- Runtime: Copilot SDK 1.0.35, Copilot runtime 1.0.112, NVIDIA-hosted
  `openai/openai/gpt-6.2-sol`, Relay 0.9.4, Helix 0.9.0.

The engineering checks validate the agent against direct calls to the installed
public skill methods; they do not establish the physical accuracy of those methods
or comprehensively grade narrative unit claims. The prepared results are SDK runs;
VS Code UI model/context/runtime differences still require the live comparison.

Repository tests passed (38 plus 2,033 subtests), as did manifest validation and both
map checks. The pre-existing tie-in skill-declaration warning remains unchanged.
Final optional checks passed: 25 integration/optimizer/report tests and two plain
environment tests. Ruff/Black hooks, local documentation links, SVG structure,
generated VS Code exports, candidate hashes, and credential absence in the shared
artifacts and final run evidence were also verified.
The optional environment's 201 installed distributions passed dependency checking.
No canonical agent, manifest, catalog entry, or engineering skill implementation
was modified, and no package was published.

## Engineering-input workflow and live presentation (2026-12-02)

The current live prompt is an ordinary request to review `study/STUDY.md` and its
CSV input tables. The shared adapter loads the current source files, validates units,
converts °C to K and preserves missing cells. Internal benchmark case IDs are no
longer part of the engineer-facing prompt. Each run freezes its input files and
saves a readable engineering note. The earlier JSON-fixture reports above remain
historical optimizer evidence.

- Two fresh actual Copilot SDK baseline/candidate pairs used the same natural prompt
  and input files. Both variants passed in both repetitions. Each baseline made
  8 logged MCP requests including 3 blocked screenings; each candidate made 1 logged
  request and no blocked screenings. Submission is excluded from those counts.
- Mean reported input tokens were 46,444.50 before and 19,352.50 after. Mean elapsed
  time was 24.52 versus 4.87 seconds; these small rehearsals do not establish general
  latency or cost gains. No calculations ran while required data were missing.
- A separate fresh candidate session read the actual CSV after supplying 40 °C for
  option C. It passed, executed all 12 required skill methods, and ranked A/B/C at
  approximately 2,018/2,248/2,463 kW. The original blank was restored afterward.
- The selected Helix workflow remains byte-identical to the frozen optimizer artifact.
  No optimizer rerun or manual change to that candidate was used for the new interface.
- [All-pairs report](../presentation/COMPARISON.md), input snapshots, submitted notes,
  evidence hashes and four offline HTML/PNG presentation pages are saved in
  `presentation/`. Screenshots were rendered from actual SDK evidence with no external
  requests, browser errors or horizontal overflow, then visually inspected. They are
  explicitly labeled as SDK recordings, not VS Code UI captures.
- Local tests: 31 integration/optimizer/comparison/study-input tests and 7 plain-path/
  study-input tests passed. Repository tests: 38 plus 2,033 subtests passed. Manifest
  and map checks passed with the same unrelated skill-declaration warning above.
- Ruff/Black hooks passed. Generated agent bodies, frozen candidate text, restored
  inputs, documentation links, evidence hashes, and absence of credentials/author
  paths in the portable presentation were checked.

The actual model/harness was NVIDIA-hosted `openai/openai/gpt-6.2-sol` through Copilot
SDK. The live VS Code UI comparison is the next user-operated verification, using
the same UI model before and after. Exports now include the common study adapter;
reload VS Code and restart the engineering MCP server before the live run. See
[PRESENTER.md](../PRESENTER.md). No canonical agent or skill implementation was changed
and no package was published.

## Directory cleanup

Python implementation and command entry points now live in `scripts/`; contract
tests live in `tests/` with a local pytest configuration. Supporting notes are in
`docs/`, and historical hand-written-candidate artifacts are in `archive/`.
Commands, VS Code tasks, subprocess paths and documentation links were updated.
Workspace configuration migrates only the known former demo MCP paths; unrelated
server definitions still raise a conflict. Raw runs and saved measurement hashes
remain unchanged; the folder cleanup is not a new model experiment.

After the cleanup, all 31 integration checks and 7 plain/input checks passed in
their intended environments. Both relocated stdio MCP processes started and exposed
the same four-tool schema. Setup preview, both installation checks, generated
workspace paths and authored documentation links passed. Repository tests passed
(38 plus 2,033 subtests), with the same existing manifest warning and current maps.

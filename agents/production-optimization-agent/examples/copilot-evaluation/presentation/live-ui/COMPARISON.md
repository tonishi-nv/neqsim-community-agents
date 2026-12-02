# Engineering-input rehearsal: before and after

Recorded tool evidence: vscode-copilot-mcp — not a screenshot of the chat UI. Model: `not captured`.

The study brief and editable CSV tables are the input source. Case, input-source and installed-code hashes and the grader match within each pair. Model/settings and exact selected instruction contents are only verified where captured; see the notices below. The intended comparison applies the previously selected workflow, without another optimization search.

## What changed and why the NVIDIA integration helps

**Artifact changed:** the agent's workflow supplement, `tool-workflow.md` → `optimized-workflow.md`. The canonical agent, engineering skill methods, study adapter, input guard and grader did not change.

- **Before:** the workflow said to read skill documents as needed, screen candidates, and submit. It left missing-input orchestration implicit.
- **After:** the selected instructions explicitly check completeness first, ask for missing data before screening, stop unchanged blocked retries, and read only needed documents. Complete cases must still execute every required skill.
- **Relay** recorded actual tool inputs and outcomes, exposing unnecessary requests behind a correct final answer. Recording alone did not improve the agent.
- **Helix evaluation** applied developer-supplied engineering and evidence checks. **Helix optimization** proposed and tested workflow text through Copilot SDK, selecting a candidate with a correctness-gated efficiency objective. The search ran beforehand; these are fresh runs of its frozen result.

Interpret the decision, strict output contract and execution separately. A failed field-reference contract alone does not establish that the agent misunderstood the engineering problem. Compass and Nemotron were not part of the prepared instruction optimization.

## Evaluation breakdown for the first supplied pair

The original strict verdict is retained. Decision/workflow checks exclude the exact missing-field path check; this is not a new semantic or free-text grader.

| Check | Before | After |
|---|---|---|
| Decision/workflow checks excluding missing-field paths | PASS | PASS |
| Missing-input field-path contract | FAIL | PASS |
| Tool-evidence checks | PASS | PASS |
| All strict checks (original verdict) | FAIL | PASS |

- Before: Missing inputs not identified by their exact paths
- Before: This is a strict field-reference mismatch. Review the submitted reference to decide whether it identifies the correct engineering input. The report does not convert it to an accepted path or change the verdict.

## Measured before and after

| Metric (mean per run) | Before | After |
|---|---:|---:|
| All strict checks (original verdict) | 0/1 passed | 1/1 passed |
| Skill documents read | 4 | 0 |
| Logged MCP requests (excluding submission) | 9 | 1 |
| Requests blocked for missing inputs | 4 | 0 |
| Actual skill calculations | 0 | 0 |
| Reported input tokens | Not captured | Not captured |
| Elapsed seconds | 32.20 | 9.09 |

## Every supplied pair

| Pair | Before → after requests | Before → after blocked requests | Before → after checks |
|---|---:|---:|---|
| 1: 20261202T190233-79cdf7352a → 20261202T215457-4f3b0b9831 | 9 → 1 | 4 → 0 | FAIL → PASS |

The screenshot pages show pair 1, not the averages. The engineering methods are unchanged screening approximations. Input-token totals include repeated and possibly cached context. These few rehearsals do not establish general speed or cost savings; UI behavior depends on its model, context and permissions.

[Input snapshot](operating-points.csv) · [Before note](before-note.md) · [After note](after-note.md) · [Evidence and hashes](evidence.json)

## Capture limits

- Full runtime configuration is unavailable. Confirm the same model, tools, and settings in the UI; this report does not verify them.
- Native model identity is not available for both runs.
- Variant labels record the requested variant; for UI runs, verify that the corresponding custom agent was selected. The label does not switch instructions.
- Exact UI instruction snapshots were not captured unless explicitly saved with the run.

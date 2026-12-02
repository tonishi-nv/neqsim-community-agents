# Engineering-input rehearsal: before and after

Recorded Copilot SDK rehearsal — not a VS Code UI capture. Model: `openai/openai/gpt-6.2-sol`.

The study brief and editable CSV tables are the input source. The original and Helix-selected workflows use the same source files, model, tools and evaluator within each pair. No optimizer rerun or hand-edit of the selected candidate was used for this interface change.

## What changed and why the NVIDIA integration helps

**Artifact changed:** the agent's workflow supplement, `tool-workflow.md` → `optimized-workflow.md`. The canonical agent, engineering skill methods, study adapter, input guard and grader did not change.

- **Before:** the workflow said to read skill documents as needed, screen candidates, and submit. It left missing-input orchestration implicit.
- **After:** the selected instructions explicitly check completeness first, ask for missing data before screening, stop unchanged blocked retries, and read only needed documents. Complete cases must still execute every required skill.
- **Relay** recorded actual tool inputs and outcomes, exposing unnecessary requests behind a correct final answer. Recording alone did not improve the agent.
- **Helix evaluation** applied developer-supplied engineering and evidence checks. **Helix optimization** proposed and tested workflow text through Copilot SDK, selecting a candidate with a correctness-gated efficiency objective. The search ran beforehand; these are fresh runs of its frozen result.

The gain measured below is fewer unnecessary requests while preserving a correct clarification. It is not a physics improvement or model-weight training. Compass and Nemotron did not contribute to this measured result.

## Measured before and after

| Metric (mean per run) | Before | After |
|---|---:|---:|
| Engineering + trace checks | 2/2 passed | 2/2 passed |
| Logged MCP requests (excluding submission) | 8 | 1 |
| Requests blocked for missing inputs | 3 | 0 |
| Actual skill calculations | 0 | 0 |
| Reported input tokens | 46,444.50 | 19,352.50 |
| Elapsed seconds | 24.52 | 4.87 |

## Every supplied pair

| Pair | Before → after requests | Before → after blocked requests | Before → after checks |
|---|---:|---:|---|
| 1: 20261202T144534-eddc6051f2 → 20261202T144635-708952e58b | 8 → 1 | 3 → 0 | PASS → PASS |
| 2: 20261202T144816-f4e4036a65 → 20261202T144831-7781c29164 | 8 → 1 | 3 → 0 | PASS → PASS |

The screenshot pages show pair 1, not the averages. The engineering methods are unchanged screening approximations. Input-token totals include repeated and possibly cached context. These few rehearsals do not establish general speed or cost savings; UI behavior depends on its model, context and permissions.

[Input snapshot](operating-points.csv) · [Before note](before-note.md) · [After note](after-note.md) · [Evidence and hashes](evidence.json)

## Separate completed-data follow-up

After the missing temperature was supplied, run `20261202T145159-eab532d92a` passed and executed 12 actual skill calculations. It ranked A / B / C. This changed-input run is not included in the before/after averages. [Completed engineering note](completed-note.md) · [Updated input snapshot](completed-operating-points.csv).

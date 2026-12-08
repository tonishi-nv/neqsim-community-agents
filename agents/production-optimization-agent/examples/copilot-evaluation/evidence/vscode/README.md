# Recorded VS Code comparison

These artifacts use actual engineering MCP records from two VS Code chats:

- Before: `20261202T190233-79cdf7352a` (baseline label).
- After: `20261202T215457-4f3b0b9831` (candidate label).

Open [the detailed comparison](COMPARISON.md), or the offline
[PDF deck](../../presentation/equinor-copilot-engineering-demo-draft.pdf). The [presentation draft](../../presentation/DEMO-DRAFT.md)
provides the speaking sequence and genuine UI screenshot placeholders.

Both saved decisions identify option C's missing suction temperature. The baseline
names the CSV column; the candidate supplies the internal field path expected by
the strict output contract. That explains FAIL → PASS in the original verdict.
The report now distinguishes this contract failure from the remaining workflow
checks and tool evidence. **The original verdict, grader and optimizer objective
were not changed.** The observation that both references name the right input is
an interpretation of the saved submissions, not a newly added semantic metric.

Execution: 9 → 1 logged requests excluding submission; 4 → 0 document reads;
4 → 0 blocked screenings; 0 → 0 actual calculations. Elapsed time was
32.20 → 9.09 seconds, including orchestration and possible approval pauses.

## Evidence coverage

The case, input source, installed skill/agent sources, and grader hashes match.
The model identity, token usage, full runtime settings, and exact selected UI
instruction snapshots were not captured. The user saw a Copilot Fusion label;
these artifacts cannot establish its exact backend model or verify that both
chats used identical settings. Confirm the model and custom-agent selection in
the UI. Do not label this pair as Sol or claim measured token/cost savings.

[comparison.json](comparison.json) embeds the decisions, evaluations, captured
configuration and original evidence hashes. Raw run links in the detailed report
refer to local ignored artifacts; they will not exist in a fresh clone. Exact
input text is in [input-snapshots.json](../input-snapshots.json).

The [SDK pairs and completed-data follow-up](../sdk-study/COMPARISON.md) are separate
measurements and are not included in this pair's numbers.

## Regenerate with saved runs

From the example directory, select new output directories:

```bash
.venv/bin/python scripts/compare_runs.py \
  20261202T190233-79cdf7352a 20261202T215457-4f3b0b9831 \
  --output-dir reports/ui-comparison-new
.venv/bin/python scripts/present_study.py \
  --pair 20261202T190233-79cdf7352a 20261202T215457-4f3b0b9831 \
  --output-dir reports/ui-pages-new
```

These commands read saved evidence and make no model calls. A fresh clone needs
its own recorded before/after runs; use their IDs instead.

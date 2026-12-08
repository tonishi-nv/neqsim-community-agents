# Recorded evidence

These are saved experiments, separate from new runs created during a live demo.

| Location | What it preserves |
|---|---|
| [vscode/](vscode/README.md) | One actual UI pair: detailed report, decisions, evaluations, captured metadata and hashes |
| [sdk-study/](sdk-study/COMPARISON.md) | Two Copilot SDK study pairs and a separate completed-data follow-up |
| [helix-optimization/](helix-optimization/COMPARISON.md) | Search provenance, selected text, exact diff and held-out measurements |
| [input-snapshots.json](input-snapshots.json) | Exact input text and SHA-256 hashes, without duplicate CSV/Markdown copies |

The snapshot bundle has `shared` tables, separate `sdk` and `vscode` study briefs,
and the SDK follow-up's completed operating-point table. Each entry retains its
original UTF-8 `text` and `sha256`. The current editable inputs remain in `study/`.

The presentation deck is the offline visual summary. Additional HTML/PNG exports
can be generated locally with `scripts/present_study.py`; they need not be committed.
Raw-run links in reports refer to ignored local recordings, not files in a fresh clone.

Earlier exploratory probes, the hand-written candidate and the rejected search
remain in [the pre-cleanup revision](https://github.com/tonishi-nv/neqsim-community-agents/tree/bf2bc92/agents/production-optimization-agent/examples/copilot-evaluation). Its
[discovery record](https://github.com/tonishi-nv/neqsim-community-agents/tree/bf2bc92/agents/production-optimization-agent/examples/copilot-evaluation/docs/DISCOVERY.md) explains the rejected approaches,
including the first search's increased token use. Their removal from the current
file tree does not change the final measurements or erase those results.

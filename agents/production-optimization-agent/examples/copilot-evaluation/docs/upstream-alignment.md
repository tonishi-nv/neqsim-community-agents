# Repository Conventions and Example Placement

This is an optional example of the existing Production Optimization Agent,
not a new agent package. Its entry point is
[production-optimization-agent-evaluation.md](../../production-optimization-agent-evaluation.md),
alongside the existing production-screening example.

| Existing convention | How this example follows it |
| --- | --- |
| [Example template](../../../../../templates/agent-template/examples/example.md) | Public input, expected agent actions, expected output, assumptions and human review |
| [Agent standard](../../../../../docs/agent-standard.md) | Existing canonical AGENT.md remains the instruction source; four required skills retain canonical IDs |
| [Manifest schema](../../../../../schemas/agent-manifest.schema.json) | Existing agent.yaml/catalog metadata remain unchanged; no NVIDIA pip package is presented as an engineering skill |
| [Contribution guide](../../../../../CONTRIBUTING.md) | Optional integration dependencies, public synthetic cases, screening claims, validation material, Ruff/Black checks |
| [Existing prompts](../../../prompts/example-prompts.md) | Links to the concrete example; the two recorded prompts are kept together in the walkthrough |
| [Agent validation notes](../../../tests/README.md) | Explain the optional checks and distinguish temporary test fixtures from actual Copilot runs |

The schema validates `agent.yaml`; it is not a schema for case inputs, traces, or
MCP submissions. Examples use a Markdown template, not a separately enforced
example JSON schema. No catalog/schema change is needed to add this example.

Copilot's plain/observed/candidate names are local generated exports under root
`.github/agents/`. They are not duplicate community catalog entries. Workspace
configuration and dependency environments are local. The canonical agent body is
read from this checkout; the source hashes are retained in each new run.

Repository-wide development remains `uv sync --locked`, pre-commit, and the existing
`tests/` and manifest/map validators. The plain `.venv-basic` environment has no NVIDIA libraries. The optional `.venv`
integration environment and its tests are separate; ordinary package consumers do not need NVIDIA libraries.

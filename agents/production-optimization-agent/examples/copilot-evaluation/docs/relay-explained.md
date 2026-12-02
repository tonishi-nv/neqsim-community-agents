# NeMo Relay: purpose, alternatives, and value in this demo

Relay provides reusable machinery around agent execution: recording calls,
organizing their lifecycle, exporting evidence, and applying middleware. Its
potential value is less custom integration code and a consistent way to observe
and control supported calls. It does not improve engineering decisions merely by
being installed. This note refers to **Relay 0.9.4**, pinned by this demo.
[Relay overview](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview).

For the next step, see [how Helix proposes, tests, and selects instruction changes](helix-explained.md).

## Where it fits

![Instrumentation choices and an illustrative middleware execution path](relay-explained.svg)

The **harness** runs the agent loop: model requests, tool calls, and subsequent
decisions. **MCP** exposes tools to that harness. Relay can wrap calls inside the
tool service; it is not the MCP protocol or the engineering calculation itself.

Native Copilot telemetry can already include detailed agent, model, and tool
activity. With appropriate content capture enabled, it can include tool arguments
and results. It is misleading to call it “high-level only.” Instrumenting the MCP
server adds visibility into internal operations that the server explicitly
instruments. **Either Relay or ordinary OpenTelemetry instrumentation can do
that.** [Copilot monitoring](https://code.visualstudio.com/docs/agents/guides/monitoring-agents).

The same instrumented MCP server could serve Copilot, Claude, and Codex. That
shares **tool-side** evidence; it does not automatically capture every harness's
model loop. Relay also documents separate integrations for local
[Claude Code](https://docs.nvidia.com/nemo/relay/v0.9.4/nemo-relay-cli/claude-code)
and [Codex](https://docs.nvidia.com/nemo/relay/v0.9.4/nemo-relay-cli/codex).
Coverage depends on the integration, hooks, and traffic routing. A custom SDK
application still needs an applicable integration or instrumentation.

## What is already available?

These occupy different layers and can be combined.

| Option | Role | When it may be enough |
|---|---|---|
| Native Copilot telemetry | Capture activity from the Copilot session. | Investigating its model requests, tool use, and latency. |
| Application logs | Record events chosen by the tool developer. | A small service with simple debugging needs. |
| OpenTelemetry (OTel) | Vendor-neutral instrumentation, telemetry conventions, and export infrastructure. | A team already has suitable instrumentation and a backend. |
| LangSmith / Langfuse | Platforms for inspecting LLM traces and connecting observations with evaluation. | Teams want an established inspection and evaluation workflow. |
| NeMo Relay | Runtime instrumentation, lifecycle handling, middleware, and exporters around supported calls. | Teams need reusable execution integration or structured trajectories. |
| NeMo Helix | Evaluation and optimization using supplied tasks, checks, and objectives. | Maintainers want to test and select instruction changes. |

OTel is **generic**, not a Copilot feature, and is not itself the storage or
dashboard backend. Relay can export through OTel into an existing observability
stack. LangSmith and Langfuse also offer instrumentation; they are not merely
screens for Relay output. See the official
[OTel introduction](https://opentelemetry.io/docs/what-is-opentelemetry/),
[LangSmith observability](https://docs.langchain.com/langsmith/observability),
[Langfuse observability](https://langfuse.com/docs/observability/overview), and
[Relay overview](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview).

## Does simpler integration mean easier maintenance?

**Potentially. Count the code and operational responsibilities it replaces.**
These are design examples, not measured maintenance savings:

| Situation | Custom approach | Where Relay could help | What remains your responsibility |
|---|---|---|---|
| Several tools need consistent records | Maintain wrappers for start/end/error handling and event fields. | Reuse a managed lifecycle and event vocabulary. | Instrument the right calls; verify errors, cancellation, and captured data. |
| Traces must feed evaluation | Write a conversion from application logs to trajectories. | Export ATIF, a structured agent trajectory format. | Adapt to the evaluator and check that required evidence is present. |
| Multiple harnesses use one tool service | Maintain instrumentation inside that service. | Reuse the same Relay integration across callers. | Propagate and verify correlation identifiers. Plain OTel can also do this. |
| Several calls need one execution policy | Duplicate policy wrappers or build an internal middleware library. | Register reusable middleware around managed calls. | Define, test, and maintain the actual policy. |

ATIF describes interaction steps, calls, and observations; its availability does
not guarantee compatibility with every evaluator. Our demo still has a
[trace adapter](../scripts/trace_adapter.py).
[Relay ATIF documentation](https://docs.nvidia.com/nemo/relay/v0.9.4/configure-plugins/observability/atif).

Relay also adds a dependency, upgrades, and integration testing. If existing OTel
instrumentation and evaluation adapters already meet the need, adding Relay may
provide little benefit. This demo does not benchmark Relay against an OTel-only
implementation.

## What does “execution middleware” mean?

Middleware is code that runs **around another operation**. It can check a request
before execution and handle the result afterward. Unlike passive logging, it can
affect whether or how the operation runs.

For example, an engineering service might reject an incomplete input before
calling a solver. This is illustrative Python pseudocode, **not Relay API code**:

```python
async def require_complete_input(request, next_call):
    missing = required_fields_missing(request)
    if missing:
        return {"status": "missing-input", "missing_fields": missing}
    return await next_call(request)
```

Other possible policies include bounded retries for transient read-only lookups,
or a cache keyed by all calculation inputs and model/tool versions. Developers
must implement the domain rules and validity conditions. Relay supplies execution
interception and conditional-execution mechanisms; these examples are not
turnkey engineering features.
[Relay middleware](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/concepts/middleware).

Control requires the call to pass through a managed execution path. Merely
receiving an event after a call cannot prevent that call. OTel instrumentation
primarily records telemetry; an application can combine it with its own policy
middleware to achieve the same architecture.
[Managed middleware lifecycle](https://docs.nvidia.com/nemo/relay/v0.9.4/instrument-applications/advanced-guide).

## What our demo actually demonstrates

The MCP server exposes `begin_case`, `read_skill`, `screen_candidate`, and
`submit_decision`. These are demo wrappers around the installed community skills.
Relay records execution at this boundary and around actual engineering-method
calls. **The missing-input guard is ordinary Python shared by both variants; it
is not implemented as Relay middleware.** See
[mcp_server.py](../scripts/mcp_server.py).

| Step | Contribution |
|---|---|
| Record with Relay | Reveal unnecessary requests behind an otherwise correct clarification. |
| Evaluate with Helix | Apply our engineering and evidence checks to the recorded submission. |
| Optimize with Helix | Generate and test workflow supplements through Copilot SDK; select using our objective. |
| Package the selected text | Combine the canonical agent with the selected supplement into a local candidate agent. |

In two recorded Copilot SDK rehearsal pairs, logged requests fell **8 → 1** and
blocked requests **3 → 0**, while checks passed **2/2 → 2/2**. Both variants made
zero engineering calculations because the input was incomplete. The changed
artifact was [the workflow supplement](../optimized-workflow.md), not the
engineering methods. These are gains from the **Helix-selected instructions**,
not proof that Relay outperforms OTel. See the complete
[before/after report and limitations](../presentation/COMPARISON.md).

## How this could work at Equinor

Engineers continue using installed agents and skills. A shared tool service can
carry instrumentation, so each engineer need not install Relay or Helix.
Maintainers collect approved representative evidence, turn failures into
regression cases, define engineering checks, evaluate proposed changes, and
review held-out results before releasing updated instructions through Git and
the existing package workflow.

Depending on the failure, the fix may belong in `AGENT.md`, `SKILL.md`, a tool, or
its schema. Our demo optimizes a separate workflow supplement. Its evaluator
currently expects Relay-derived evidence; native-only telemetry would need an
adapter. This is a demo integration choice, not a universal Helix requirement.

The practical reason to adopt Relay is reusable execution integration and evidence
handling. Adopt it where those reduce work; retain native telemetry and existing
observability infrastructure where they already serve the team.

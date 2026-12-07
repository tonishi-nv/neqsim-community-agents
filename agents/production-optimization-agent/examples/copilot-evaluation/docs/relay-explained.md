# What Relay contributes

**NeMo Relay provides reusable execution handling around agent and tool calls:**
recording, lifecycle events, middleware and evidence export. In this demo it records
the engineering-tool boundary. Helix evaluates and optimizes; Relay does not change
the instructions. This note refers to the pinned **Relay 0.9.4**.
[NVIDIA overview](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/overview).

![Harness telemetry, instrumented tools and middleware](relay-explained.svg)

## Where it sits

Copilot is the harness: it runs the model/tool loop. MCP exposes the engineering
tools. Relay wraps operations inside the tool service, including calls to the
installed community skill methods.

Native Copilot telemetry can already contain detailed model/tool activity,
arguments and results when enabled. Tool-service instrumentation adds the internal
operations that the developer chooses to record. Either Relay or ordinary
OpenTelemetry can instrument that layer.
[Copilot monitoring](https://code.visualstudio.com/docs/agents/guides/monitoring-agents).

A shared MCP service can expose the same recorded tools to Copilot, Claude or
Codex. This shares tool-side evidence; it does not automatically capture each
harness's model loop. Relay also has specific CLI integrations for
[Claude Code](https://docs.nvidia.com/nemo/relay/v0.9.4/nemo-relay-cli/claude-code)
and [Codex](https://docs.nvidia.com/nemo/relay/v0.9.4/nemo-relay-cli/codex).

## How it complements existing observability

| Option | Role |
|---|---|
| Application logs | Record events chosen by the tool developer. Often sufficient for simple debugging. |
| Native Copilot telemetry | Capture the session's agent, model and tool activity. |
| OpenTelemetry | Vendor-neutral instrumentation, conventions and export infrastructure; an external backend stores and displays the data. |
| LangSmith / Langfuse | LLM instrumentation, trace inspection and evaluation workflows. |
| Relay | Managed execution lifecycle, middleware and exporters around supported calls. |
| Helix | Evaluation and optimization against supplied tasks, metrics and objectives. |

OTel is generic, not a Copilot feature. It **does export** telemetry. Relay can
export through OTel into an existing backend, so the two can be complementary.
LangSmith and Langfuse also supply instrumentation, not just trace viewers.
[OTel](https://opentelemetry.io/docs/what-is-opentelemetry/) ·
[Relay OTel exporter](https://docs.nvidia.com/nemo/relay/v0.9.4/configure-plugins/observability/opentelemetry) ·
[LangSmith](https://docs.langchain.com/langsmith/observability) ·
[Langfuse](https://langfuse.com/docs/observability/overview).

## What “reusable integration” means

| Repeated work | Relay facility | What developers still own |
|---|---|---|
| Wrap several tools with start/end/error records | Shared lifecycle and event vocabulary | Instrumentation coverage and data handling |
| Feed execution evidence into evaluation | ATIF trajectory export | Evaluator adapter and evidence validation |
| Serve multiple harnesses through one MCP service | Reuse tool-side instrumentation | Verified correlation with each harness session |
| Apply one policy around several managed calls | Middleware | The policy, tests and failure handling |

These can reduce custom plumbing. They do not establish lower maintenance cost:
Relay adds dependencies, upgrades and integration tests. If existing OTel and
evaluation adapters already meet the need, it may add little value. This demo has
no OTel-only benchmark. Its [ATIF adapter](../scripts/trace_adapter.py) also shows
that structured export is not automatic compatibility with every evaluator.
[ATIF documentation](https://docs.nvidia.com/nemo/relay/v0.9.4/configure-plugins/observability/atif).

## Middleware example

Middleware runs around an operation. It can inspect the request before execution
and handle the result afterward. For example, a service can reject incomplete
input before invoking a solver. Illustrative pseudocode:

```python
async def require_complete_input(request, next_call):
    missing = required_fields_missing(request)
    if missing:
        return {"status": "missing-input", "missing_fields": missing}
    return await next_call(request)
```

This is not Relay API code. Other policies might cache results using all inputs
and tool versions, or retry transient read-only lookups within a fixed limit.
Relay supplies interception mechanisms; developers implement the domain policy.
The call must pass through the managed path—receiving a later event cannot block
it. OTel can record telemetry alongside ordinary application middleware too.
[Relay middleware](https://docs.nvidia.com/nemo/relay/v0.9.4/about-nemo-relay/concepts/middleware).

## Demonstrated value and deployment

Relay helps expose unnecessary requests behind a useful final answer. The saved
[UI pair](../presentation/live-ui/comparison/COMPARISON.md) shows **9 → 1 requests**
before submission after applying Helix-selected instructions. That improvement
belongs to the instruction change, not to Relay alone. The shared missing-input
guard is ordinary Python; it is not Relay middleware.

Engineers could use a centrally instrumented tool service without installing
Relay or Helix themselves. Maintainers would collect approved traces, turn recurring
issues into regression cases, test changes and release reviewed packages through
Git. Native telemetry and existing backends can remain in place.

This evaluator expects Relay-derived evidence; native-only traces would need an
adapter. That is a demo integration choice, not a universal Helix requirement.
See [Helix explained](helix-explained.md) for the next step.

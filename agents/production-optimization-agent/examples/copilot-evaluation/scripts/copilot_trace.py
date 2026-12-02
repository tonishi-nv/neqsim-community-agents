"""Convert actual Copilot SDK session events to ATIF for Compass; keep source IDs."""

import json
from pathlib import Path

from engineering import digest, write_json
from nhx_evals_sdk.values.evidence import parse_atif


def convert(directory):
    directory = Path(directory)
    path = directory / "copilot-events.jsonl"
    events = [json.loads(line) for line in path.read_text().splitlines()]
    metadata = json.loads((directory / "metadata.json").read_text())
    steps = []
    call_steps = {}
    for event in events:
        data = event.get("data", {})
        kind = event["type"]
        if kind in ("user.message", "assistant.message"):
            step = {
                "step_id": len(steps) + 1,
                "source": "user" if kind == "user.message" else "agent",
                "message": data.get("content", ""),
                "timestamp": event["timestamp"],
                "extra": {"source_event_id": event["id"], "source_event_type": kind},
            }
            calls = data.get("toolRequests", [])
            if calls:
                step["tool_calls"] = [
                    {
                        "tool_call_id": c["toolCallId"],
                        "function_name": c["name"],
                        "arguments": c.get("arguments", {}),
                    }
                    for c in calls
                ]
                for c in calls:
                    call_steps[c["toolCallId"]] = step
            steps.append(step)
        elif kind == "tool.execution_complete":
            call_id = data["toolCallId"]
            if call_id not in call_steps:
                raise ValueError(
                    "Actual tool result has no preceding assistant call: " + call_id
                )
            content = data.get("result", {}).get("content")
            if content is None:
                content = json.dumps(data.get("error", {}))
            if not isinstance(content, str):
                content = json.dumps(content)
            call_steps[call_id].setdefault("observation", {"results": []})[
                "results"
            ].append(
                {
                    "source_call_id": call_id,
                    "content": content,
                    "extra": {
                        "source_event_id": event["id"],
                        "success": data.get("success"),
                    },
                }
            )
    trace = {
        "schema_version": "ATIF-v1.7",
        "session_id": metadata["copilot_session_id"],
        "agent": {"name": "copilot-sdk/production-optimization-agent", "version": "1"},
        "steps": steps,
        "extra": {
            "source": "actual Copilot SDK session events",
            "source_sha256": digest(path),
            "run_id": directory.name,
            "transformations": [
                "retain complete user/assistant messages and actual tool requests",
                "attach actual tool completions by original toolCallId",
                "omit timing/debug/delta events",
            ],
            "atomic_relay_trace": "tool-trace.atif.json",
            "fabricated_events": False,
        },
    }
    parse_atif(trace)
    write_json(directory / "copilot-trajectory.atif.json", trace)
    return trace

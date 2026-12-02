"""Map recorded Relay tool start/end events to ATIF, preserving IDs and payloads.

Relay's native ATIF exporter omits call arguments for tools without a surrounding
LLM request. This adapter uses actual Relay events, never invents LLM turns, and
retains the raw exporter output alongside this derived tool-boundary trace.
"""

import json

from engineering import digest


def from_relay_events(path, run_id):
    events = [json.loads(line) for line in path.read_text().splitlines()]
    ends = {
        e["uuid"]: e
        for e in events
        if e.get("category") == "tool" and e.get("scope_category") == "end"
    }
    steps = []
    for event in events:
        if event.get("category") != "tool" or event.get("scope_category") != "start":
            continue
        call_id = event["uuid"]
        end = ends.get(call_id)
        step = {
            "step_id": len(steps) + 1,
            "source": "agent",
            "message": "",
            "timestamp": event["timestamp"],
            "tool_calls": [
                {
                    "tool_call_id": call_id,
                    "function_name": event["name"],
                    "arguments": event.get("data") or {},
                }
            ],
            "extra": {
                "source": "actual Relay tool start/end events",
                "parent_event_uuid": event.get("parent_uuid"),
            },
        }
        if end:
            step["observation"] = {
                "results": [
                    {
                        "source_call_id": call_id,
                        "content": json.dumps(end.get("data")),
                        "extra": {
                            "tool_result": end.get("data"),
                            "relay_end_timestamp": end["timestamp"],
                        },
                    }
                ]
            }
        steps.append(step)
    return {
        "schema_version": "ATIF-v1.7",
        "session_id": run_id,
        "agent": {"name": "engineering-tool-boundary", "version": "1"},
        "steps": steps,
        "extra": {
            "scope": "tool execution only; no model turns reconstructed",
            "source_event_file": path.name,
            "source_sha256": digest(path),
            "transformation": "pair actual tool start/end UUIDs; preserve arguments and results",
        },
    }

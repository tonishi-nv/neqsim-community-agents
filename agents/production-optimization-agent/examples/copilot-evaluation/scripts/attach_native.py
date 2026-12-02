"""Attach genuine OTLP spans by an observed run ID or explicit session ID, never by time alone."""

import argparse
import json
from pathlib import Path

from engineering import HERE, digest, write_json
from observability import build_report, native_summary, spans_from


def trace_id(span):
    return (
        span.get("traceId")
        or span.get("trace_id")
        or span.get("context", {}).get("traceId")
        or span.get("spanContext", {}).get("traceId")
    )


def attach(directory, source, session_id=None):
    directory = Path(directory)
    source = Path(source)
    spans = []
    for line in source.read_text().splitlines():
        spans.extend(spans_from(json.loads(line)))
    marker = session_id or directory.name
    matching = [s for s in spans if marker in json.dumps(s)]
    ids = {trace_id(s) for s in matching if trace_id(s)}
    selected = [s for s in spans if trace_id(s) in ids] if ids else matching
    if not selected:
        raise ValueError(
            "No spans contain this run ID/session ID. Enable content capture and export the matching session; no time-based match was assumed."
        )
    out = directory / "copilot-native.jsonl"
    # Preserve prior attached native evidence instead of silently replacing it.
    if out.exists():
        raise ValueError(
            "Native evidence already attached; preserve it and inspect native-correlation.json"
        )
    out.write_text("".join(json.dumps(s) + "\n" for s in selected))
    write_json(
        directory / "native-correlation.json",
        {
            "method": "observed marker in native span content plus shared native trace IDs",
            "marker": marker,
            "marker_type": "explicit session ID" if session_id else "MCP run_id",
            "source_file": str(source.resolve()),
            "source_sha256": digest(source),
            "native_trace_ids": sorted(ids),
            "matched_spans": len(selected),
            "distributed_trace_parent_link": False,
        },
    )
    if (directory / "decision.json").exists():
        build_report(directory)
    return native_summary(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run")
    p.add_argument("--source", type=Path, default=HERE / "traces/copilot-otlp.jsonl")
    p.add_argument("--session-id")
    a = p.parse_args()
    if a.run == "latest":
        paths = sorted(
            (HERE / "runs").glob("*/decision.json"), key=lambda x: x.stat().st_mtime
        )
        if not paths:
            raise SystemExit("No submitted run")
        directory = paths[-1].parent
    else:
        directory = Path(a.run)
        if not directory.is_dir():
            directory = HERE / "runs" / a.run
    try:
        print(json.dumps(attach(directory, a.source, a.session_id), indent=2))
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(str(e))

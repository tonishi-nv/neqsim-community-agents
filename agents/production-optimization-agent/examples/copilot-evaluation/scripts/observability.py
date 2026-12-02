"""Small local OTLP receiver and evidence viewer, not a production telemetry backend."""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import DecodeError
from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import (
    ExportLogsServiceRequest,
)
from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2 import (
    ExportMetricsServiceRequest,
)
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
)

HERE = Path(__file__).resolve().parent.parent
LOCK = threading.Lock()
MAX_BYTES = 16 * 1024 * 1024


def spans_from(value):
    """Read OTLP JSON envelopes and flat span exports; preserve original attributes."""
    if isinstance(value, list):
        for item in value:
            yield from spans_from(item)
    elif isinstance(value, dict):
        if "name" in value and any(
            k in value for k in ("spanId", "span_id", "spanContext", "context")
        ):
            yield value
        else:
            for key in (
                "resourceSpans",
                "scopeSpans",
                "spans",
                "resource_spans",
                "scope_spans",
                "data",
                "span",
            ):
                if key in value:
                    yield from spans_from(value[key])


def attributes(span):
    value = span.get("attributes", {})
    if isinstance(value, dict):
        return value
    result = {}
    for item in value:
        raw = item.get("value", {})
        v = next(iter(raw.values()), None)
        if "intValue" in raw:
            v = int(v)
        result[item["key"]] = v
    return result


def native_summary(path):
    spans = []
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            try:
                spans.extend(spans_from(json.loads(line)))
            except json.JSONDecodeError:
                continue
    names = [s.get("name", "") for s in spans]
    model_spans = [
        s
        for s in spans
        if attributes(s).get("gen_ai.operation.name") in ("chat", "generate_content")
    ]
    counts = {}
    for field in ("input_tokens", "output_tokens"):
        values = [attributes(s).get("gen_ai.usage." + field) for s in model_spans]
        counts[field] = (
            sum(values) if values and all(isinstance(x, int) for x in values) else None
        )
    return {
        "span_count": len(spans),
        "span_names": [
            n for n in names if n.startswith(("invoke_agent", "chat ", "execute_tool "))
        ],
        "agent_spans": sum(
            "invoke_agent" in n or n.startswith("agent ") for n in names
        ),
        "model_spans": len(model_spans),
        "tool_spans": sum(n.startswith(("execute_tool ", "tool ")) for n in names),
        "models": sorted(
            {str(attributes(s).get("gen_ai.request.model")) for s in model_spans}
        ),
        "session_ids": sorted(
            {
                str(attributes(s)["gen_ai.conversation.id"])
                for s in spans
                if attributes(s).get("gen_ai.conversation.id")
            }
        ),
        "token_usage": counts,
        "source": str(path),
        "fabricated_spans": False,
    }


def page(title, body):
    return (
        '<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'
        + html.escape(title)
        + "</title><style>body{font:16px system-ui;max-width:1100px;margin:35px auto;padding:0 20px;color:#19232e}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f7;padding:16px}td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd}a{color:#1768a0}.ok{color:#176b38}.fail{color:#b02c2c}</style><h1>"
        + html.escape(title)
        + "</h1>"
        + body
        + "</html>"
    )


def build_report(directory):
    directory = Path(directory)
    meta = json.loads((directory / "metadata.json").read_text())
    decision = json.loads((directory / "decision.json").read_text())
    score = (
        json.loads((directory / "evaluation.json").read_text())
        if (directory / "evaluation.json").exists()
        else None
    )
    native = native_summary(directory / "copilot-native.jsonl")
    body = (
        "<p>Surface: <b>"
        + html.escape(meta["surface"])
        + "</b> · Case: "
        + html.escape(meta["case_id"])
        + " · Variant: "
        + html.escape(meta["variant"])
        + "</p>"
    )
    body += "<p>Relay evidence covers real engineering tools. Native Copilot spans are shown separately; no distributed-parent relationship is assumed.</p>"
    if score:
        body += (
            '<h2 class="'
            + ("ok" if score["passed"] else "fail")
            + '">'
            + ("PASS" if score["passed"] else "FAIL")
            + "</h2>"
        )
        body += (
            "<details><summary>Helix scores and checking rules</summary><pre>"
            + html.escape(json.dumps(score, indent=2))
            + "</pre></details>"
        )
    body += (
        "<h2>Engineering decision</h2><p>Action: <b>"
        + html.escape(decision.get("action", "unknown"))
        + "</b> · Shortlist: "
        + html.escape(", ".join(decision.get("ranked_candidate_ids", [])) or "none")
        + " · Excluded: "
        + html.escape(", ".join(decision.get("excluded_candidate_ids", [])) or "none")
        + "</p>"
    )
    body += "<p>" + html.escape(decision.get("reason", "")) + "</p>"
    body += (
        "<details><summary>Actual structured submission</summary><pre>"
        + html.escape(json.dumps(decision, indent=2))
        + "</pre></details>"
    )
    observed = json.loads((directory / "observed.json").read_text())
    if observed:
        from engineering import WARNING_FIELDS

        body += "<h2>Upstream skill results captured by Relay</h2><table><tr><th>Candidate</th><th>Power (kW)</th><th>Skill warnings</th></tr>"
        for candidate, result in observed.items():
            skills = result["skills"]
            power = skills["neqsim-compressor-power-screening"]["gas_power_kw"]
            warnings = ", ".join(
                name.removeprefix("neqsim-") + ": " + str(skills[name][field])
                for name, field in WARNING_FIELDS.items()
            )
            body += (
                "<tr><td>"
                + html.escape(candidate)
                + "</td><td>"
                + f"{power:.3f}"
                + "</td><td>"
                + html.escape(warnings)
                + "</td></tr>"
            )
        body += "</table>"
    body += (
        "<h2>Native Copilot telemetry</h2><p>"
        + str(native["model_spans"])
        + " model calls · "
        + str(native["tool_spans"])
        + " MCP calls · "
        + str(native["agent_spans"])
        + " agent spans</p>"
    )
    body += "<p>Zero spans means no native telemetry is attached to this run; it does not imply that the runtime did no work.</p>"
    body += (
        "<details><summary>Native usage and event names</summary><pre>"
        + html.escape(json.dumps(native, indent=2))
        + "</pre></details>"
    )
    body += "<h2>Actual MCP request history</h2><table><tr><th>Tool</th><th>Candidate / skill</th><th>Outcome</th></tr>"
    calls = directory / "tool-calls.jsonl"
    for line in calls.read_text().splitlines() if calls.exists() else []:
        call = json.loads(line)
        args = call.get("arguments", {})
        result = call.get("result", {})
        outcome = call.get("error") or result.get("status") or "completed"
        body += (
            "<tr><td>"
            + html.escape(call["name"])
            + "</td><td>"
            + html.escape(str(args.get("candidate_id", args.get("skill_id", ""))))
            + "</td><td>"
            + html.escape(str(outcome))
            + "</td></tr>"
        )
    body += "</table>"
    body += "<h2>Evidence</h2><ul>"
    for name in (
        "metadata.json",
        "case.json",
        "decision.json",
        "observed.json",
        "tool-calls.jsonl",
        "relay-events.jsonl",
        "relay-native.atif.json",
        "tool-trace.atif.json",
        "copilot-trajectory.atif.json",
        "copilot-native.jsonl",
        "copilot-events.jsonl",
        "native-correlation.json",
        "evaluation.json",
        "helix/report.html",
    ):
        if (directory / name).is_file():
            body += '<li><a href="' + name + '">' + name + "</a></li>"
    body += "</ul>"
    (directory / "report.html").write_text(page("Copilot engineering evidence", body))


def dashboard():
    body = "<p>Actual MCP submissions and Helix evaluations. Refresh to see new runs.</p><table><tr><th>Run</th><th>Case / variant</th><th>Surface</th><th>Evaluation</th></tr>"
    for path in sorted((HERE / "runs").glob("*/metadata.json"), reverse=True):
        meta = json.loads(path.read_text())
        result = path.parent / "evaluation.json"
        status = (
            ("PASS" if json.loads(result.read_text())["passed"] else "FAIL")
            if result.exists()
            else meta["status"]
        )
        link = (
            "/runs/" + path.parent.name + "/report.html"
            if (path.parent / "report.html").exists()
            else "/runs/" + path.parent.name + "/metadata.json"
        )
        body += (
            '<tr><td><a href="'
            + link
            + '">'
            + html.escape(path.parent.name)
            + "</a></td><td>"
            + html.escape(meta["case_id"] + " / " + meta["variant"])
            + "</td><td>"
            + html.escape(meta["surface"])
            + "</td><td>"
            + status
            + "</td></tr>"
        )
    capture = HERE / "traces/copilot-otlp.jsonl"
    body += (
        "</table><h2>Collector</h2><pre>"
        + html.escape(json.dumps(native_summary(capture), indent=2))
        + "</pre>"
    )
    return page("Copilot demo: traces and evaluation", body)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            payload = dashboard().encode()
            kind = "text/html"
        elif path == "/health":
            payload = b'{"status":"ok"}'
            kind = "application/json"
        else:
            if not re.fullmatch(
                r"/runs/[A-Za-z0-9_-]+/(?:[A-Za-z0-9_.-]+|helix/[A-Za-z0-9_.-]+)", path
            ):
                self.send_error(404)
                return
            target = (HERE / path.lstrip("/")).resolve()
            if (
                not target.is_relative_to(HERE / "runs")
                or not target.is_file()
                or target.suffix not in (".json", ".jsonl", ".html")
            ):
                self.send_error(404)
                return
            payload = target.read_bytes()
            kind = "text/html" if target.suffix == ".html" else "application/json"
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        signal = urlsplit(self.path).path
        message_types = {
            "/v1/traces": ExportTraceServiceRequest,
            "/v1/logs": ExportLogsServiceRequest,
            "/v1/metrics": ExportMetricsServiceRequest,
        }
        if signal not in message_types:
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BYTES:
                raise ValueError("Invalid request size")
            payload = self.rfile.read(length)
            if self.headers.get("Content-Encoding") == "gzip":
                import io

                with gzip.GzipFile(fileobj=io.BytesIO(payload)) as stream:
                    payload = stream.read(MAX_BYTES + 1)
                if len(payload) > MAX_BYTES:
                    raise ValueError("Decoded request too large")
            if "json" in self.headers.get("Content-Type", ""):
                value = json.loads(payload)
            else:
                message = message_types[signal]()
                message.ParseFromString(payload)
                value = MessageToDict(message)
            directory = HERE / "traces"
            directory.mkdir(exist_ok=True)
            name = (
                "copilot-otlp.jsonl"
                if signal == "/v1/traces"
                else "copilot-" + signal.rsplit("/", 1)[1] + ".jsonl"
            )
            with LOCK, (directory / name).open("a") as f:
                f.write(json.dumps(value) + "\n")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b"{}")
        except (ValueError, TypeError, KeyError, OSError, DecodeError):
            self.send_error(400, "Invalid OTLP payload")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4318)
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as e:
        raise SystemExit(
            f"Cannot bind port {args.port}: {e}. Choose --port and update the Copilot endpoint to match."
        )
    print(
        f"Collector and evidence viewer: http://127.0.0.1:{server.server_port}/",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

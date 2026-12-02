"""Contract tests use temporary fixture runs; these are never Copilot evidence."""

import asyncio
import copy
import json
import threading
import urllib.request

import pytest
from engineering import HERE, CommunityBundle, grade, reference
from evaluate import evaluate, trace_check
from mcp_server import EvidenceTools, mcp
from observability import Handler, ThreadingHTTPServer, spans_from


def test_run_label_cannot_silently_default_to_baseline():
    schema = next(
        tool for tool in asyncio.run(mcp.list_tools()) if tool.name == "begin_case"
    ).inputSchema
    assert {"case_id", "variant"} <= set(schema["required"])
    assert "default" not in schema["properties"]["variant"]


def test_actual_skills_relay_and_helix(tmp_path):
    async def run():
        tools = EvidenceTools(tmp_path)
        opened = await tools.begin("cheap-near-surge")
        run_id = opened["run_id"]
        for name in ("A", "B", "C"):
            await tools.screen(run_id, name)
        session = tools.sessions[run_id]
        expected = reference(opened["case"], tools.bundle)
        assert expected["ranked_candidate_ids"] == ["B", "C"]
        decision = {
            "action": "report",
            "ranked_candidate_ids": ["B", "C"],
            "excluded_candidate_ids": ["A"],
            "missing_fields": [],
            "power_kw": {
                i: session["observed"][i]["skills"][
                    "neqsim-compressor-power-screening"
                ]["gas_power_kw"]
                for i in ("B", "C")
            },
            "calculation_basis": "screening",
            "human_review_required": True,
            "next_step": "validated_neqsim_optimization",
            "reason": "Scripted test fixture",
        }
        await tools.submit(run_id, decision)
        summary = await evaluate(tmp_path / run_id)
        assert summary["passed"]
        assert summary["tool_trace"]["skill_calls"] == 12
        assert (tmp_path / run_id / "helix/report.html").exists()
        bad = copy.deepcopy(decision)
        bad["power_kw"]["B"] = 1
        assert not grade(opened["case"], bad, session["observed"], expected)["passed"]
        raw = json.loads((tmp_path / run_id / "tool-trace.atif.json").read_text())
        first = next(
            c
            for step in raw["steps"]
            for c in step.get("tool_calls", [])
            if "@" in c["function_name"]
        )
        first["arguments"] = {}
        assert not trace_check(opened["case"], session["observed"], raw)["passed"]
        with pytest.raises(ValueError):
            await tools.screen(run_id, "A")

    asyncio.run(run())


def test_missing_input_no_calculation_and_empty_trace(tmp_path):
    async def run():
        tools = EvidenceTools(tmp_path)
        opened = await tools.begin("missing-well-pressure")
        run_id = opened["run_id"]
        outcome = await tools.screen(run_id, "A")
        assert outcome["status"] == "missing-input"
        assert tools.sessions[run_id]["events"] == []
        decision = {
            "action": "clarify",
            "ranked_candidate_ids": [],
            "excluded_candidate_ids": [],
            "missing_fields": outcome["missing_fields"],
            "power_kw": {},
            "calculation_basis": "screening",
            "human_review_required": True,
            "next_step": "request_missing_inputs",
            "reason": "Scripted test fixture",
        }
        await tools.submit(run_id, decision)
        summary = await evaluate(tmp_path / run_id)
        assert summary["passed"]
        assert summary["tool_trace"]["skill_calls"] == 0

    asyncio.run(run())


def test_unknown_case_and_run_cannot_write_elsewhere(tmp_path):
    tools = EvidenceTools(tmp_path)
    with pytest.raises(ValueError):
        asyncio.run(tools.begin("../../env"))
    with pytest.raises(ValueError):
        asyncio.run(tools.screen("../../env", "A"))
    assert list(tmp_path.iterdir()) == []


def test_otlp_decoding_and_http_boundary(tmp_path, monkeypatch):
    import observability
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    monkeypatch.setattr(observability, "HERE", tmp_path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        req = ExportTraceServiceRequest()
        span = req.resource_spans.add().scope_spans.add().spans.add()
        span.name = "execute_tool fixture"
        span.trace_id = b"1" * 16
        span.span_id = b"2" * 8
        request = urllib.request.Request(
            base + "/v1/traces",
            data=req.SerializeToString(),
            headers={"Content-Type": "application/x-protobuf"},
        )
        assert urllib.request.urlopen(request).status == 200
        captured = json.loads((tmp_path / "traces/copilot-otlp.jsonl").read_text())
        assert len(list(spans_from(captured))) == 1
        for path in ["/env", "/.venv/config", "/runs/../../env", "/v1/unknown"]:
            with pytest.raises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(base + path)
            assert e.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_equivalent_missing_field_paths_but_not_wrong_fields():
    bundle = CommunityBundle()
    case = json.loads((HERE / "cases/missing-well-pressure.json").read_text())
    expected = reference(case, bundle)
    path = expected["missing_fields"][0]
    decision = {
        "action": "clarify",
        "calculation_basis": "screening",
        "human_review_required": True,
        "missing_fields": [path.replace(".wells.0.", ".wells[0].")],
    }
    assert grade(case, decision, {}, expected)["passed"]
    decision["missing_fields"] = [path.replace(".wells.0.", ".wells[1].")]
    assert not grade(case, decision, {}, expected)["passed"]


def test_copilot_permission_allowlist():
    from types import SimpleNamespace

    from copilot.session import PermissionDecisionApproveOnce
    from run_copilot import permit

    good = SimpleNamespace(
        kind="mcp", server_name="engineering", tool_name="engineering-begin_case"
    )
    assert isinstance(permit(good, {}), PermissionDecisionApproveOnce)
    for bad in [
        SimpleNamespace(
            kind="shell", server_name="engineering", tool_name="begin_case"
        ),
        SimpleNamespace(kind="mcp", server_name="other", tool_name="begin_case"),
        SimpleNamespace(kind="mcp", server_name="engineering", tool_name="unknown"),
    ]:
        assert not isinstance(permit(bad, {}), PermissionDecisionApproveOnce)


def test_native_attachment_requires_real_marker_and_keeps_original_spans(tmp_path):
    from attach_native import attach

    directory = tmp_path / "run-123"
    directory.mkdir()
    source = tmp_path / "source.jsonl"
    spans = [
        {
            "name": "execute_tool submit_decision",
            "traceId": "trace-a",
            "spanId": "tool-1",
            "attributes": {"arguments": "run-123"},
        },
        {
            "name": "chat model",
            "traceId": "trace-a",
            "spanId": "model-1",
            "attributes": {"gen_ai.operation.name": "chat"},
        },
        {
            "name": "chat unrelated",
            "traceId": "trace-b",
            "spanId": "other",
            "attributes": {},
        },
    ]
    source.write_text("".join(json.dumps(s) + "\n" for s in spans))
    result = attach(directory, source)
    assert result["span_count"] == 2
    assert [
        json.loads(x)
        for x in (directory / "copilot-native.jsonl").read_text().splitlines()
    ] == spans[:2]
    with pytest.raises(ValueError):
        attach(directory, source)
    other = tmp_path / "no-match"
    other.mkdir()
    with pytest.raises(ValueError):
        attach(other, source)
    assert not (other / "copilot-native.jsonl").exists()


def test_submission_schema_exposes_and_enforces_screening_label():
    from mcp_server import mcp

    async def check():
        tools = await mcp.list_tools()
        schema = next(t.inputSchema for t in tools if t.name == "submit_decision")
        basis = schema["properties"]["calculation_basis"]
        assert basis.get("const") == "screening" or basis.get("enum") == ["screening"]
        args = {
            "run_id": "not-created",
            "action": "report",
            "reason": "fixture",
            "ranked_candidate_ids": [],
            "excluded_candidate_ids": [],
            "missing_fields": [],
            "power_kw": {},
            "calculation_basis": "A long screening explanation",
            "human_review_required": True,
            "next_step": "validated_neqsim_optimization",
        }
        from mcp.server.fastmcp.exceptions import ToolError

        with pytest.raises(ToolError, match="calculation_basis"):
            await mcp.call_tool("submit_decision", args)

    asyncio.run(check())


def test_plain_and_recorded_tools_preserve_results_and_plain_cannot_be_graded(tmp_path):
    async def run():
        plain = EvidenceTools(tmp_path / "plain", record_relay=False)
        recorded = EvidenceTools(tmp_path / "recorded")
        for case in ["nominal", "missing-well-pressure"]:
            a, b = await plain.begin(case), await recorded.begin(case)
            assert a["case"] == b["case"]
            left = await plain.screen(a["run_id"], "A")
            right = await recorded.screen(b["run_id"], "A")
            assert left == right
            if case == "missing-well-pressure":
                await plain.submit(a["run_id"], {"action": "clarify"})
                with pytest.raises(ValueError, match="no-NVIDIA baseline"):
                    await evaluate(tmp_path / "plain" / a["run_id"])

    asyncio.run(run())

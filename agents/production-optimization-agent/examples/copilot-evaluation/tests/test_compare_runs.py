"""Report contract checks; temporary fixture records are not model-run evidence."""

import json

import compare_runs as report
import pytest


@pytest.fixture
def pair(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "HERE", tmp_path)
    for run_id, variant, count in [
        ("before", "baseline", 3),
        ("after", "candidate", 0),
    ]:
        root = tmp_path / "runs" / run_id
        root.mkdir(parents=True)
        data = {
            "metadata.json": {
                "run_id": run_id,
                "variant": variant,
                "case_id": "missing-well-pressure",
                "case_sha256": "case",
                "surface": "vscode-copilot-mcp",
                "status": "submitted",
                "elapsed_s": 10,
                "provenance": {"source_sha256": {"skill": "hash"}},
            },
            "decision.json": {"action": "clarify"},
            "evaluation.json": {
                "passed": True,
                "grader_sha256": "grader",
                "tool_trace": {"skill_calls": 0},
            },
        }
        for name, value in data.items():
            (root / name).write_text(json.dumps(value))
        calls = [{"name": "begin_case"}, {"name": "submit_decision"}]
        calls += [
            {"name": "screen_candidate", "result": {"status": "missing-input"}}
        ] * count
        (root / "tool-calls.jsonl").write_text("\n".join(json.dumps(c) for c in calls))
    return tmp_path


def test_ui_pair_without_native_does_not_claim_zero_model_calls(pair):
    out = report.compare_runs("before", "after", pair / "report")
    result = json.loads((out / "comparison.json").read_text())
    assert result["before"]["metrics"]["model_calls"] is None
    assert result["after"]["metrics"]["blocked_screen_requests"] == 0
    text = (out / "COMPARISON.md").read_text()
    assert "| Native model calls | not captured | not captured | unknown |" in text
    assert "| Screen requests | 3 | 0 | -3 |" in text
    assert "Full runtime configuration is unavailable" in text
    with pytest.raises(ValueError, match="already exists"):
        report.compare_runs("before", "after", out)


@pytest.mark.parametrize(
    "field,value",
    [("case_sha256", "different"), ("surface", "copilot-sdk"), ("variant", "baseline")],
)
def test_reject_incompatible_pair(pair, field, value):
    path = pair / "runs/after/metadata.json"
    data = json.loads(path.read_text())
    data[field] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        report.compare_runs("before", "after", pair / "report")
    assert not (pair / "report").exists()


def test_reject_different_native_models(pair):
    for run_id, model in [("before", "model-one"), ("after", "model-two")]:
        span = {
            "name": "chat " + model,
            "spanId": run_id,
            "attributes": {
                "gen_ai.operation.name": "chat",
                "gen_ai.request.model": model,
            },
        }
        (pair / "runs" / run_id / "copilot-native.jsonl").write_text(json.dumps(span))
    with pytest.raises(ValueError, match="model identities differ"):
        report.compare_runs("before", "after", pair / "report")


def test_failed_evaluation_is_preserved_in_report(pair):
    path = pair / "runs/after/evaluation.json"
    data = json.loads(path.read_text())
    data["passed"] = False
    path.write_text(json.dumps(data))
    out = report.compare_runs("before", "after", pair / "report")
    text = (out / "COMPARISON.md").read_text()
    assert "| Helix engineering + trace checks | PASS | FAIL | changed |" in text
    assert "At least one run failed" in text


def test_plain_first_run_cannot_be_used_as_instrumented_before(pair):
    path = pair / "runs/before/metadata.json"
    value = json.loads(path.read_text())
    value["instrumentation"] = "none"
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="instrumented unchanged rerun"):
        report.compare_runs("before", "after", pair / "report")


def test_changed_study_sources_cannot_be_compared(pair):
    path = pair / "runs/after/metadata.json"
    value = json.loads(path.read_text())
    value["input_source"] = {"source_sha256": {"operating-points.csv": "changed"}}
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="Study input files"):
        report.compare_runs("before", "after", pair / "report")

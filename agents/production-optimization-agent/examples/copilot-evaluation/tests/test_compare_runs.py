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
    assert "| All strict checks (original verdict) | PASS | FAIL |" in text
    assert "At least one run failed" in text


def test_field_reference_failure_is_explained_without_regrading(pair):
    path = pair / "runs/before/evaluation.json"
    data = json.loads(path.read_text())
    data.update(
        passed=False,
        workflow={
            "passed": False,
            "failures": [report.FIELD_PATH_FAILURE],
            "expected_action": "clarify",
        },
        tool_trace={"passed": True, "failures": [], "skill_calls": 0},
    )
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    decision_path = pair / "runs/before/decision.json"
    decision_path.write_text(
        json.dumps(
            {"action": "clarify", "missing_fields": ["sheet.csv: Option C temperature"]}
        )
    )
    out = report.compare_runs("before", "after", pair / "report")
    saved = json.loads((out / "comparison.json").read_text())["before"]
    assert saved["check_breakdown"]["decision_checks"] == "PASS"
    assert saved["check_breakdown"]["field_path_contract"] == "FAIL"
    assert saved["metrics"]["passed"] is False
    assert path.read_bytes() == original
    text = (out / "COMPARISON.md").read_text()
    assert "sheet.csv: Option C temperature" in text
    assert "strict field-reference mismatch" in text


def test_other_failures_are_not_hidden_by_field_reference_breakdown():
    breakdown = report.evaluation_breakdown(
        {
            "passed": False,
            "workflow": {
                "passed": False,
                "expected_action": "clarify",
                "failures": [report.FIELD_PATH_FAILURE, "Wrong action"],
            },
            "tool_trace": {"passed": False},
        }
    )
    assert breakdown["decision_checks"] == "FAIL"
    assert breakdown["tool_evidence"] == "FAIL"
    assert (
        report.evaluation_breakdown({"passed": False})["decision_checks"]
        == "not evaluated"
    )


def test_offline_pages_preserve_failure_and_missing_ui_capture(pair, monkeypatch):
    import present_study

    monkeypatch.setattr(present_study, "HERE", pair)
    for run_id in ("before", "after"):
        root = pair / "runs" / run_id
        meta_path = root / "metadata.json"
        meta = json.loads(meta_path.read_text())
        meta.update(case_id=present_study.STUDY_ID, input_source={})
        meta_path.write_text(json.dumps(meta))
        for name in (
            "STUDY.md",
            "design-basis.csv",
            "fluid.csv",
            "wells.csv",
            "manifolds.csv",
        ):
            (root / ("input-" + name)).write_text(
                "Test fixture, not a recorded model run\n"
            )
        (root / "input-operating-points.csv").write_text(
            "option,discharge_pressure_bara,suction_temperature_degC\nC,110,\n"
        )
        (root / "engineering-note.md").write_text("Fixture clarification\n")
    score_path = pair / "runs/before/evaluation.json"
    score = json.loads(score_path.read_text())
    score.update(
        passed=False,
        workflow={
            "passed": False,
            "expected_action": "clarify",
            "failures": [report.FIELD_PATH_FAILURE],
        },
    )
    score_path.write_text(json.dumps(score))
    out = present_study.render([("before", "after")], pair / "pages")
    page = (out / "02-before-after.html").read_text()
    assert "All strict checks (original verdict)</td><td>FAIL</td><td>PASS" in page
    assert "strict field-reference mismatch" in page
    assert "Native model identity is not available" in page
    evidence = json.loads((out / "evidence.json").read_text())
    assert evidence["model"] == "not captured"
    assert evidence["pairs"][0]["before"]["metrics"]["passed"] is False
    assert evidence["pairs"][0]["before"]["evaluation"] == score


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

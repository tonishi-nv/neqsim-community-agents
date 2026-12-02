"""Optimizer contract tests; fixtures are not experimental evidence."""

import argparse
import json

import optimize_workflow as optimization
import pytest
import report_optimization
from configure_integration import agent_body
from engineering import HERE, CommunityBundle, digest


def row(passed=True, blocked=0, requests=5):
    return {
        "run_id": "fixture",
        "metadata": {"case_id": "fixture-case"},
        "metrics": {
            "passed": passed,
            "blocked_screen_requests": blocked,
            "logged_mcp_requests": requests,
            "input_tokens": 50000,
        },
    }


def test_efficiency_cannot_compensate_for_any_failed_task():
    good = row(blocked=4, requests=20)
    assert optimization.score_runs([good]) > 0
    assert optimization.score_runs([good, row(passed=False)]) == 0
    assert optimization.score_runs([]) == 0
    assert optimization.score_runs([row()]) > optimization.score_runs([good])


def test_token_objective_requires_measurement_and_rewards_less_context():
    smaller = row()
    smaller["metrics"]["input_tokens"] = 20000
    assert optimization.score_runs([smaller]) > optimization.score_runs([row()])
    smaller["metrics"]["input_tokens"] = None
    with pytest.raises(ValueError, match="captured input-token usage"):
        optimization.score_runs([smaller])


def test_custom_workflow_preserves_canonical_agent_without_legacy_addition(tmp_path):
    custom = tmp_path / "workflow.md"
    custom.write_text("Unique reviewed workflow.")
    canonical = CommunityBundle().definition.split("---", 2)[2].strip()
    assert (
        agent_body("candidate", custom) == canonical + "\n\nUnique reviewed workflow."
    )


def test_default_candidate_is_the_measured_helix_artifact():
    selected = (HERE / "optimized-workflow.md").read_bytes()
    assert (
        selected
        == (HERE / "evidence/helix-optimization/candidate-workflow.md").read_bytes()
    )
    canonical = CommunityBundle().definition.split("---", 2)[2].strip()
    assert agent_body("candidate") == canonical + "\n\n" + selected.decode()


def test_heldout_inputs_cover_different_contracts_and_complete_tasks():
    assert not set(optimization.TRAIN) & set(optimization.HOLDOUT)
    bundle = CommunityBundle()
    case = json.loads((HERE / "cases/missing-manifold-length.json").read_text())
    missing = bundle.missing(case)
    assert len(missing) == 1 and missing[0].endswith("manifolds.0.flowline_length_km")
    # Efficiency is optional in the actual upstream method. Its documented
    # default must remain usable; an overly broad "all absent fields block" rule fails.
    optional = json.loads(
        (HERE / "cases/missing-compressor-efficiency.json").read_text()
    )
    assert bundle.missing(optional) == []
    assert bundle.evaluate(optional, "B")
    complete = json.loads((HERE / "cases/complete-reordered.json").read_text())
    assert bundle.missing(complete) == []
    for candidate in complete["candidates"]:
        assert bundle.evaluate(complete, candidate)
    fresh_missing = json.loads(
        (HERE / "cases/missing-suction-temperature.json").read_text()
    )
    assert bundle.missing(fresh_missing) == [
        "candidates.C.skills.neqsim-compressor-power-screening.evaluate.suction_temperature"
    ]
    for name in optimization.HOLDOUT[1:]:
        case = json.loads((HERE / "cases" / f"{name}.json").read_text())
        assert bundle.missing(case) == []
        for candidate in case["candidates"]:
            assert bundle.evaluate(case, candidate)


def test_evaluator_uses_helix_dotted_path_and_returns_real_feedback_contract(
    tmp_path, monkeypatch
):
    async def fixture_runs(*_args):
        return [row()]

    monkeypatch.setattr(optimization, "run_cases", fixture_runs)
    monkeypatch.setattr(
        optimization, "evidence_summary", lambda rows: [{"fixture": True}]
    )
    evaluator = optimization.CopilotEvaluator(
        argparse.Namespace(objective="total-work"), tmp_path, None
    )
    result = evaluator.evaluate(
        trial_number=0,
        suggestions={"agent.workflow": "Fixture instructions"},
        trial_overlay={},
        rep=0,
    )
    assert (
        tmp_path / "trial-000-rep-0/workflow.md"
    ).read_text() == "Fixture instructions"
    feedback = result.reasoning_for_metric("quality_gated_efficiency")
    assert len(feedback) == 1
    assert feedback[0].task_id == "fixture-case"
    assert json.loads(feedback[0].reasoning) == {"fixture": True}


def test_report_rejects_edited_candidate_before_writing_output(tmp_path):
    experiment = tmp_path / "experiment"
    experiment.mkdir()
    (experiment / "experiment.json").write_text("{}")
    (experiment / "selection.json").write_text(
        json.dumps({"candidate_sha256": "original-hash"})
    )
    (experiment / "holdout.json").write_text("[]")
    (experiment / "candidate-workflow.md").write_text("Changed after selection")
    output = tmp_path / "report"
    with pytest.raises(ValueError, match="Candidate changed after selection"):
        report_optimization.report(experiment, output)
    assert not output.exists()


def test_report_rejects_missing_heldout_repetitions(tmp_path, monkeypatch):
    monkeypatch.setattr(report_optimization, "HERE", tmp_path)
    (tmp_path / "tool-workflow.md").write_text("Original instructions")
    experiment = tmp_path / "experiment"
    experiment.mkdir()
    candidate = experiment / "candidate-workflow.md"
    candidate.write_text("Selected instructions")
    (experiment / "experiment.json").write_text(
        json.dumps(
            {
                "baseline_workflow_sha256": digest(tmp_path / "tool-workflow.md"),
                "holdout": ["case-one"],
                "holdout_repeats": 2,
            }
        )
    )
    (experiment / "selection.json").write_text(
        json.dumps({"candidate_sha256": digest(candidate)})
    )
    (experiment / "holdout.json").write_text("[]")
    output = tmp_path / "report"
    with pytest.raises(ValueError, match="Incomplete held-out repetitions"):
        report_optimization.report(experiment, output)
    assert not output.exists()

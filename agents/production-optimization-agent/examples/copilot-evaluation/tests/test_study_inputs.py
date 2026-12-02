"""Engineering-table contracts; temporary fixtures are not model evidence."""

import asyncio
import csv
import io
import json
import shutil

import pytest
from engineering import HERE, CommunityBundle
from mcp_server import EvidenceTools
from study_inputs import STUDY_ID, load_study


@pytest.fixture
def study(tmp_path):
    path = tmp_path / "study"
    shutil.copytree(HERE / "study", path)
    return path


def edit_csv(path, change):
    reader = csv.DictReader(io.StringIO(path.read_text()))
    rows = list(reader)
    change(rows)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_same_public_inputs_and_explicit_temperature_conversion(study):
    case, _, _ = load_study(study)
    fixture = json.loads((HERE / "cases/missing-suction-temperature.json").read_text())
    assert case["candidates"] == fixture["candidates"]
    assert case["fluid_composition"] == fixture["fluid_composition"]
    assert CommunityBundle().missing(case) == [
        "candidates.C.skills.neqsim-compressor-power-screening.evaluate.suction_temperature"
    ]
    edit_csv(
        study / "operating-points.csv",
        lambda rows: rows[2].update(suction_temperature_degC="0"),
    )
    updated, _, _ = load_study(study)
    assert (
        updated["candidates"]["C"]["skills"]["neqsim-compressor-power-screening"][
            "evaluate"
        ]["suction_temperature"]
        == 273.15
    )
    assert CommunityBundle().missing(updated) == []


def test_changed_engineering_input_changes_actual_result(study):
    def complete(rows):
        rows[2]["suction_temperature_degC"] = "40"

    edit_csv(study / "operating-points.csv", complete)
    before, _, source_before = load_study(study)
    edit_csv(
        study / "operating-points.csv",
        lambda rows: rows[2].update(discharge_pressure_bara="120"),
    )
    after, _, source_after = load_study(study)
    bundle = CommunityBundle()
    b = bundle.evaluate(before, "C")["skills"]["neqsim-compressor-power-screening"][
        "gas_power_kw"
    ]
    a = bundle.evaluate(after, "C")["skills"]["neqsim-compressor-power-screening"][
        "gas_power_kw"
    ]
    assert a > b
    assert source_after["source_sha256"] != source_before["source_sha256"]


@pytest.mark.parametrize(
    "column,value,match",
    [("unit", "barg", "Unexpected unit"), ("value", "NaN", "finite")],
)
def test_incompatible_units_and_nonfinite_values_rejected(study, column, value, match):
    edit_csv(study / "design-basis.csv", lambda rows: rows[0].update({column: value}))
    with pytest.raises(ValueError, match=match):
        load_study(study)


def test_plain_run_snapshots_files_and_preserves_missing_input(study, tmp_path):
    async def run():
        tools = EvidenceTools(
            tmp_path / "runs", record_relay=False, study_directory=study
        )
        first = await tools.begin(STUDY_ID)
        directory = tmp_path / "runs" / first["run_id"]
        snapshot = (directory / "input-operating-points.csv").read_text()
        edit_csv(
            study / "operating-points.csv",
            lambda rows: rows[2].update(suction_temperature_degC="40"),
        )
        assert (await tools.screen(first["run_id"], "C"))["status"] == "missing-input"
        assert (directory / "input-operating-points.csv").read_text() == snapshot
        submitted = await tools.submit(
            first["run_id"],
            {
                "reason": "Fixture request for option C suction temperature.",
                "missing_fields": [
                    "candidates.C.skills.neqsim-compressor-power-screening.evaluate.suction_temperature"
                ],
            },
        )
        assert (
            "option C, column suction_temperature_degC"
            in (directory / "engineering-note.md").read_text()
        )
        assert submitted["engineering_note"] == str(directory / "engineering-note.md")
        second = await tools.begin(STUDY_ID)
        assert "skills" in await tools.screen(second["run_id"], "C")
        assert not (directory / "relay-events.jsonl").exists()

    asyncio.run(run())

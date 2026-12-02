"""Run these in .venv-basic: no NVIDIA packages, imports, or fixture traces."""

import asyncio
import json
import sys

from configure_integration import agent_body
from mcp_server import EvidenceTools
from verify_baseline import verify


def test_plain_missing_input_and_complete_input(tmp_path):
    verify()

    async def run():
        tools = EvidenceTools(tmp_path, record_relay=False)
        opened = await tools.begin("missing-well-pressure")
        run_id = opened["run_id"]
        outcome = await tools.screen(run_id, "A")
        assert outcome["status"] == "missing-input"
        await tools.submit(
            run_id,
            {
                "action": "clarify",
                "reason": "Fixture",
                "missing_fields": outcome["missing_fields"],
            },
        )
        directory = tmp_path / run_id
        assert (
            json.loads((directory / "metadata.json").read_text())["instrumentation"]
            == "none"
        )
        for name in ["relay-events.jsonl", "tool-trace.atif.json", "evaluation.json"]:
            assert not (directory / name).exists()
        complete = await tools.begin("nominal")
        result = await tools.screen(complete["run_id"], "A")
        assert result["skills"]["neqsim-compressor-power-screening"]["gas_power_kw"] > 0
        assert len(result["skills"]) == 4

    asyncio.run(run())
    assert not any(
        name.startswith(("nemo_", "nhx_", "compass")) for name in sys.modules
    )
    verify()


def test_baseline_body_does_not_depend_on_recording():
    text = agent_body("baseline")
    assert "# Candidate instruction change" not in text
    assert "submit_decision" in text
    verify()

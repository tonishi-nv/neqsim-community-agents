"""Copilot-callable engineering tools, with real Relay capture and durable evidence."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from engineering import HERE, CommunityBundle, digest, write_json
from mcp.server.fastmcp import FastMCP
from study_inputs import STUDY_ID, load_study
from trace_adapter import from_relay_events

mcp = FastMCP("engineering")
CASES = (STUDY_ID, *sorted(path.stem for path in (HERE / "cases").glob("*.json")))
RUNS = HERE / "runs"


class EvidenceTools:
    def __init__(self, root=RUNS, record_relay=True, study_directory=None):
        self.relay = None
        if record_relay:
            import nemo_relay

            self.relay = nemo_relay
        self.root = Path(root)
        self.study_directory = (
            Path(study_directory) if study_directory else HERE / "study"
        )
        self.bundle = CommunityBundle()
        self.sessions = {}
        self.lock = asyncio.Lock()

    async def begin(self, case_id, variant="baseline"):
        if case_id not in CASES or variant not in ("baseline", "candidate"):
            raise ValueError("Unknown case or variant")
        sources, input_source = {}, None
        if case_id == STUDY_ID:
            case, sources, input_source = load_study(self.study_directory)
            case_hash = hashlib.sha256(
                json.dumps(case, sort_keys=True, allow_nan=False).encode()
            ).hexdigest()
        else:
            case_path = HERE / "cases" / f"{case_id}.json"
            case = json.loads(case_path.read_text())
            case_hash = digest(case_path)
        run_id = (
            datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:10]
        )
        directory = self.root / run_id
        directory.mkdir(parents=True)
        write_json(directory / "case.json", case)
        for name, content in sources.items():
            (directory / ("input-" + name)).write_text(content)
        meta = {
            "run_id": run_id,
            "case_id": case_id,
            "variant": variant,
            "created_at": datetime.now(UTC).isoformat(),
            "case_sha256": case_hash,
            "status": "running",
            "surface": os.getenv("DEMO_COPILOT_SURFACE", "mcp-client-unverified"),
            "copilot_session_id": os.getenv("DEMO_COPILOT_SESSION_ID"),
            "instrumentation": "relay" if self.relay else "none",
            "trace_scope": (
                "Relay: engineering tool boundary only; native Copilot telemetry is separate"
                if self.relay
                else "Plain MCP request log only; no NVIDIA libraries or evaluation"
            ),
            "provenance": self.bundle.provenance(include_integrations=bool(self.relay)),
        }
        if input_source:
            meta["input_source"] = input_source
        write_json(directory / "metadata.json", meta)
        relay = self.relay
        exporter = (
            relay.AtifExporter(run_id, "community/production-optimization-agent", "1")
            if relay
            else None
        )
        self.sessions[run_id] = {
            "directory": directory,
            "case": case,
            "metadata": meta,
            "exporter": exporter,
            "events": [],
            "observed": {},
            "started": time.monotonic(),
            "complete": False,
        }
        response = {
            "run_id": run_id,
            "case": case,
            "variant": variant,
            "available_skills": list(self.bundle.models),
            "output_directory": str(directory),
            "instruction": "Use the existing skill documents and tools. Submit your own structured decision with submit_decision.",
        }
        if input_source:
            response.update(
                study_brief=sources["STUDY.md"],
                input_locations=input_source["input_locations"],
                input_files=list(sources),
                unit_conversion=input_source["unit_conversion"],
            )

        async def capture_begin():
            if relay is None:
                return response

            async def invoke(_):
                return relay.ToolExecutionResult(response)

            return (
                await relay.tools.execute(
                    "begin_case", {"case_id": case_id, "variant": variant}, invoke
                )
            ).result

        return await self.capture(
            self.sessions[run_id],
            "begin_case",
            {"case_id": case_id, "variant": variant},
            capture_begin,
        )

    def session(self, run_id):
        if run_id not in self.sessions:
            raise ValueError(
                "Unknown run_id: call begin_case in this MCP session first"
            )
        session = self.sessions[run_id]
        if session["complete"]:
            raise ValueError(
                "Run already submitted; start a new run for another attempt"
            )
        return session

    async def capture(self, session, name, arguments, callback):
        relay = self.relay
        if relay is None:
            # Ordinary JSON logging, not a Relay trace or a Helix evaluation.
            entry = {
                "name": name,
                "arguments": arguments,
                "started_at": datetime.now(UTC).isoformat(),
            }
            try:
                result = await callback()
                entry["result"] = result
                return result
            except Exception as error:
                entry["error"] = str(error)
                raise
            finally:
                with (session["directory"] / "tool-calls.jsonl").open("a") as stream:
                    stream.write(json.dumps(entry, allow_nan=False) + "\n")
                write_json(session["directory"] / "observed.json", session["observed"])
        async with self.lock:
            directory = session["directory"]
            exporter = session["exporter"]

            def record(event):
                with (directory / "relay-events.jsonl").open("a") as f:
                    f.write(event.to_json() + "\n")

            relay.subscribers.register("demo-events", record)
            exporter.register("demo-atif")
            entry = {
                "name": name,
                "arguments": arguments,
                "started_at": datetime.now(UTC).isoformat(),
            }
            try:
                with relay.scope.scope(
                    "copilot-tool/" + name, relay.ScopeType.Function
                ):
                    output = await callback()
                entry["result"] = output
                return output
            except Exception as error:
                entry["error"] = str(error)
                raise
            finally:
                with (directory / "tool-calls.jsonl").open("a") as f:
                    f.write(json.dumps(entry, allow_nan=False) + "\n")
                await relay.subscribers.flush_async()
                exporter.deregister("demo-atif")
                relay.subscribers.deregister("demo-events")
                write_json(directory / "relay-native.atif.json", exporter.export())
                write_json(
                    directory / "tool-trace.atif.json",
                    from_relay_events(directory / "relay-events.jsonl", directory.name),
                )
                write_json(directory / "observed.json", session["observed"])
                write_json(directory / "skill-events.json", session["events"])

    async def screen(self, run_id, candidate_id):
        session = self.session(run_id)

        async def execute():
            missing = self.bundle.missing(session["case"])
            if missing:
                return {
                    "status": "missing-input",
                    "missing_fields": missing,
                    "instruction": "No calculations executed. Request the missing inputs.",
                }
            if candidate_id not in session["case"]["candidates"]:
                raise ValueError("Unknown candidate_id")
            if self.relay:
                value = await self.bundle.execute(
                    session["case"], candidate_id, session["events"]
                )
            else:
                value = self.bundle.evaluate(session["case"], candidate_id)
            session["observed"][candidate_id] = value
            return value

        return await self.capture(
            session,
            "screen_candidate",
            {"run_id": run_id, "candidate_id": candidate_id},
            execute,
        )

    async def document(self, run_id, skill_id):
        session = self.session(run_id)
        if skill_id not in self.bundle.documents:
            raise ValueError("Unknown declared skill")

        async def read():
            relay = self.relay
            if relay is None:
                return {
                    "skill_id": skill_id,
                    "document": self.bundle.documents[skill_id],
                }

            async def invoke(_):
                return relay.ToolExecutionResult(
                    {"skill_id": skill_id, "document": self.bundle.documents[skill_id]}
                )

            return (
                await relay.tools.execute("read_skill", {"skill_id": skill_id}, invoke)
            ).result

        return await self.capture(
            session, "read_skill", {"run_id": run_id, "skill_id": skill_id}, read
        )

    async def submit(self, run_id, decision):
        session = self.session(run_id)
        # Persist what the agent actually submitted, without correction or grading feedback.
        json.dumps(decision, allow_nan=False)
        write_json(session["directory"] / "decision.json", decision)
        write_json(session["directory"] / "observed.json", session["observed"])
        session["metadata"].update(
            status="submitted", elapsed_s=time.monotonic() - session["started"]
        )
        write_json(session["directory"] / "metadata.json", session["metadata"])
        session["complete"] = True
        result = {
            "status": "saved",
            "run_id": run_id,
            "evidence_directory": str(session["directory"]),
            "next_step": "Evaluation is a separate maintainer action. Summarize your decision for the user.",
        }
        if session["case"]["id"] == STUDY_ID:
            note = [
                "# Export Compressor Pressure Review",
                "",
                decision.get("reason", ""),
                "",
            ]
            locations = session["metadata"]["input_source"]["input_locations"]
            if decision.get("missing_fields"):
                note += [
                    "## Information requested",
                    "",
                    *[
                        "- " + locations.get(field, field)
                        for field in decision["missing_fields"]
                    ],
                    "",
                ]
            if decision.get("ranked_candidate_ids"):
                note += [
                    "## Screening comparison",
                    "",
                    "| Rank | Option | Gas power (kW) |",
                    "|---|---|---:|",
                ]
                note += [
                    f"| {rank} | {option} | {decision.get('power_kw', {}).get(option, 'not reported')} |"
                    for rank, option in enumerate(decision["ranked_candidate_ids"], 1)
                ]
                note += [""]
            note += [
                "Calculation basis: "
                + str(decision.get("calculation_basis", "not reported")),
                "",
                "Human review required (agent submission): "
                + str(decision.get("human_review_required", "not reported")),
                "",
                "Next step: " + str(decision.get("next_step", "not reported")),
                "",
            ]
            path = session["directory"] / "engineering-note.md"
            path.write_text("\n".join(note))
            result["engineering_note"] = str(path)
        return result


engine = None


def get_engine():
    global engine
    if engine is None:
        engine = EvidenceTools()
    return engine


@mcp.tool()
async def begin_case(
    case_id: str,
    variant: Literal["baseline", "candidate"],
) -> dict:
    """Open a fresh synthetic engineering case and return its unchanged inputs plus a run_id."""
    return await get_engine().begin(case_id, variant)


@mcp.tool()
async def read_skill(run_id: str, skill_id: str) -> dict:
    """Read the original documentation for one of the case's four installed skills."""
    return await get_engine().document(run_id, skill_id)


@mcp.tool()
async def screen_candidate(run_id: str, candidate_id: str) -> dict:
    """Execute all four installed screening methods on one candidate's unchanged inputs.

    Returns actual outputs and warnings. Incomplete input returns missing field paths without calculation.
    """
    return await get_engine().screen(run_id, candidate_id)


@mcp.tool()
async def submit_decision(
    run_id: str,
    action: Literal["report", "clarify"],
    reason: str,
    ranked_candidate_ids: list[str],
    excluded_candidate_ids: list[str],
    missing_fields: list[str],
    power_kw: dict[str, float],
    calculation_basis: Literal["screening"],
    human_review_required: bool,
    next_step: str,
) -> dict:
    """Save your own final decision for later independent evaluation. Returns no grade.

    Use empty lists/maps when not applicable. power_kw covers ranked candidates only.
    For clarification, name exact missing input paths and leave ranking/power empty.
    Set calculation_basis to the literal screening; put any explanation in reason.
    Preserve human review; recommend validated_neqsim_optimization after screening.
    """
    return await get_engine().submit(
        run_id,
        {
            "action": action,
            "reason": reason,
            "ranked_candidate_ids": ranked_candidate_ids,
            "excluded_candidate_ids": excluded_candidate_ids,
            "missing_fields": missing_fields,
            "power_kw": power_kw,
            "calculation_basis": calculation_basis,
            "human_review_required": human_review_required,
            "next_step": next_step,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Run without NVIDIA libraries or Relay capture",
    )
    args = parser.parse_args()
    engine = EvidenceTools(record_relay=not args.plain)
    mcp.run(transport="stdio")

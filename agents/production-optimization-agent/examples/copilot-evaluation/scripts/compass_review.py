"""Optional bounded Compass analysis of actual Copilot SDK ATIF trajectories."""

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import yaml
from compass.cli.main import (
    _build_llm,
    _compile_evidence,
    _configured_trace_loader,
    _run_compass_signals,
)
from compass.cli.output import RunResult
from compass.config import RunConfig
from dotenv import dotenv_values

HERE = Path(__file__).resolve().parent.parent


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + "\n")


async def main(args):
    if importlib.metadata.version("nemo-compass") != "0.1.0":
        raise ValueError("Review adapter for this Compass version")
    sessions = json.loads(args.index.read_text())
    output = (
        HERE / "reports" / ("compass-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S"))
    )
    output.mkdir(parents=True)
    rows = []
    sources = []
    for session in sessions:
        for run_id in session["runs"]:
            source = HERE / "runs" / run_id / "copilot-trajectory.atif.json"
            if not source.exists():
                raise ValueError("No actual Copilot ATIF for " + run_id)
            raw = source.read_bytes()
            trace = json.loads(raw)
            rows.append(trace)
            sources.append(
                {
                    "path": str(source.relative_to(HERE)),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "session_id": trace["session_id"],
                    "run_id": run_id,
                }
            )
    corpus = output / "corpus.atif.jsonl"
    corpus.write_text("".join(json.dumps(r) + "\n" for r in rows))
    write(output / "sources.json", sources)
    config = RunConfig(
        trace={"atif": {"path": str(corpus)}},
        output_path=str(output / "insights.yml"),
        model="openai/" + args.model,
        api_base="https://inference-api.nvidia.com/v1",
        max_tokens=8192,
        compass_signals={
            "anomaly_and_patterns": False,
            "grader_failure_patterns": False,
            "user_sentiment": False,
            "tool_issues": {},
            "ethos_divergence": {"ethos_path": str(HERE / "docs/ETHOS.md")},
        },
    )
    (output / "config.yaml").write_text(yaml.safe_dump(config.model_dump(mode="json")))
    snapshot = _configured_trace_loader(config.trace).load()
    status = {
        "status": "import-validated",
        "traces": len(snapshot),
        "source": "actual Copilot SDK trajectories",
        "analysis_model": args.model,
        "compass_version": "0.1.0",
        "compiler_requested": args.compile,
    }
    write(output / "status.json", status)
    print("Compass imported", len(snapshot), "actual Copilot traces.", flush=True)
    if args.prepare_only:
        return 0
    key = os.getenv("INFERENCE_KEY") or (
        dotenv_values(args.env_file, interpolate=False).get("INFERENCE_KEY")
        if args.env_file
        else None
    )
    if not key:
        raise ValueError("Set INFERENCE_KEY or --env-file")
    try:
        signals = await asyncio.wait_for(
            _run_compass_signals(
                config.compass_signals, snapshot, lambda: _build_llm(config, key)
            ),
            timeout=args.timeout,
        )
        write(output / "signals.json", [s.model_dump(mode="json") for s in signals])
        status.update(
            status="signals-complete", problems=sum(len(s.problems) for s in signals)
        )
        write(output / "status.json", status)
        if args.compile:
            result = RunResult(trace_count=len(snapshot), evidence=signals, insights=[])
            insights = await asyncio.wait_for(
                _compile_evidence(
                    config,
                    key,
                    snapshot,
                    result,
                    SimpleNamespace(activity=""),
                    datetime.now(UTC),
                ),
                timeout=args.timeout,
            )
            write(
                output / "insights.json", [i.model_dump(mode="json") for i in insights]
            )
            status.update(status="complete", insights=len(insights))
    except TimeoutError:
        status.update(status="timeout", timeout_seconds=args.timeout)
    except (RuntimeError, ValueError, OSError) as e:
        status.update(status="error", error=str(e).replace(key, "[REDACTED]")[:1500])
    write(output / "status.json", status)
    write(
        HERE / "reports/latest-compass.json",
        {"path": str(output.relative_to(HERE)), **status},
    )
    print(json.dumps(status, indent=2), flush=True)
    print("Evidence:", output, flush=True)
    return 0 if status["status"] in ("signals-complete", "complete") else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "index", type=Path, nargs="?", default=HERE / "rehearsals/latest.json"
    )
    p.add_argument("--model", default="openai/openai/gpt-6.2-sol")
    p.add_argument("--env-file", type=Path)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--prepare-only", action="store_true")
    p.add_argument("--compile", action="store_true")
    raise SystemExit(asyncio.run(main(p.parse_args())))

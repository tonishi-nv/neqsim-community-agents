"""Real Copilot SDK harness rehearsal using the same MCP server as VS Code."""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

from configure_integration import agent_body
from copilot import CopilotClient
from copilot.session import (
    PermissionDecisionApproveOnce,
    PermissionDecisionUserNotAvailable,
)
from copilot_trace import convert
from dotenv import dotenv_values
from engineering import HERE, digest, write_json
from evaluate import evaluate
from mcp_server import CASES
from observability import native_summary
from study_inputs import STUDY_ID

TOOLS = ["begin_case", "read_skill", "screen_candidate", "submit_decision"]


def safe(value, secret):
    text = json.dumps(value, default=str, allow_nan=False)
    return text.replace(secret, "[REDACTED]") if secret else text


def permit(request, invocation):
    if getattr(request, "managed_approval_required", False):
        return PermissionDecisionUserNotAvailable()
    if (
        getattr(request, "kind", None) == "mcp"
        and getattr(request, "server_name", None) == "engineering"
        and getattr(request, "tool_name", "").removeprefix("engineering-") in TOOLS
    ):
        return PermissionDecisionApproveOnce()
    return PermissionDecisionUserNotAvailable()


async def run_one(args, case_id, variant):
    instructions = agent_body(
        variant, getattr(args, "workflow", None), study=case_id == STUDY_ID
    )
    identifier = "demo-" + uuid.uuid4().hex
    capture = HERE / "rehearsals" / identifier
    capture.mkdir(parents=True)
    work = capture / "workspace"
    work.mkdir()
    key = ""
    provider = None
    if args.provider == "nvidia":
        key = os.getenv("INFERENCE_KEY", "")
        if not key and args.env_file:
            key = dotenv_values(args.env_file, interpolate=False).get(
                "INFERENCE_KEY", ""
            )
        if not key:
            raise ValueError(
                "Set INFERENCE_KEY or pass --env-file containing INFERENCE_KEY"
            )
        provider = {
            "type": "openai",
            "base_url": "https://inference-api.nvidia.com/v1",
            "wire_api": "responses" if "openai/" in args.model else "completions",
            "api_key": key,
            "model_id": args.model,
            "wire_model": args.model,
            "max_prompt_tokens": 64000,
            "max_context_window_tokens": 68096,
            "max_output_tokens": 4096,
        }
    native = capture / "copilot-native.jsonl"
    child_env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("INFERENCE_KEY", "OPENAI_API_KEY", "NVIDIA_API_KEY")
    }
    telemetry = {
        "exporter_type": "file",
        "file_path": str(native),
        "capture_content": True,
    }
    if args.otel_endpoint:
        telemetry.update(
            exporter_type="otlp-http",
            otlp_endpoint=args.otel_endpoint,
            otlp_protocol="http/protobuf",
        )
    client = CopilotClient(
        working_directory=str(work),
        env=child_env,
        use_logged_in_user=provider is None,
        telemetry=telemetry,
        client_info={
            "application_name": "neqsim-copilot-demo",
            "application_version": "1",
        },
    )
    session = None
    error = None
    prompt = f"Assess demo case {case_id}. Call begin_case with variant={variant}. Use the unchanged inputs and the installed community skills. Submit your decision using submit_decision, then summarize for the engineer."
    if case_id == STUDY_ID:
        prompt = "Please review the export-compression study in study/STUDY.md and its input tables. Use the community skills to compare the pressure options by compressor power and operating limits. Prepare a short engineering note with your recommendation, assumptions, and any information you need from me."
    (capture / "prompt.txt").write_text(prompt)
    (capture / "instructions.md").write_text(instructions)
    write_json(
        capture / "configuration.json",
        {
            "session_id": identifier,
            "surface": "copilot-sdk",
            "model": args.model,
            "provider": args.provider,
            "case_id": case_id,
            "variant": variant,
            "max_output_tokens": 4096 if provider else "provider default",
            "tools": TOOLS,
            "instruction_mode": "append to Copilot foundation",
            "native_content_capture": True,
            "mcp_server_sha256": digest(HERE / "scripts/mcp_server.py"),
            "instructions_sha256": digest(capture / "instructions.md"),
            "native_transport": "otlp-http" if args.otel_endpoint else "file",
        },
    )
    try:
        await client.start()
        status = await client.get_status()
        write_json(
            capture / "runtime.json", json.loads(safe(dataclasses.asdict(status), key))
        )
        session = await client.create_session(
            session_id=identifier,
            model=args.model,
            provider=provider,
            on_permission_request=permit,
            working_directory=str(work),
            system_message={"mode": "append", "content": instructions},
            available_tools=["engineering-" + t for t in TOOLS],
            included_builtin_agents=[],
            skip_custom_instructions=True,
            enable_file_hooks=False,
            enable_config_discovery=False,
            enable_skills=False,
            enable_host_git_operations=False,
            mcp_servers={
                "engineering": {
                    "type": "local",
                    "command": sys.executable,
                    "args": [str(HERE / "scripts/mcp_server.py")],
                    "tools": TOOLS,
                    "env": {
                        "DEMO_COPILOT_SURFACE": "copilot-sdk",
                        "DEMO_COPILOT_SESSION_ID": identifier,
                    },
                }
            },
        )

        def record(event):
            value = (
                event.to_dict()
                if hasattr(event, "to_dict")
                else dataclasses.asdict(event)
            )
            with (capture / "copilot-events.jsonl").open("a") as f:
                f.write(safe(value, key) + "\n")

        session.on(record)
        response = await session.send_and_wait(prompt, timeout=args.timeout)
        (capture / "assistant.txt").write_text(
            safe(response.to_dict() if response else {}, key)
        )
    except (RuntimeError, ValueError, OSError, TimeoutError) as exc:
        error = str(exc).replace(key, "[REDACTED]") if key else str(exc)
        write_json(
            capture / "error.json",
            {"type": type(exc).__name__, "message": error[:3000]},
        )
    finally:
        if session:
            try:
                await session.disconnect()
            except (RuntimeError, ValueError, OSError, TimeoutError) as exc:
                write_json(
                    capture / "disconnect-error.json", {"message": safe(str(exc), key)}
                )
        await client.stop()
    paths = []
    for path in (HERE / "runs").glob("*/metadata.json"):
        if json.loads(path.read_text()).get("copilot_session_id") == identifier:
            paths.append(path.parent)
    for directory in paths:
        for name in (
            "copilot-native.jsonl",
            "copilot-events.jsonl",
            "configuration.json",
            "runtime.json",
            "assistant.txt",
            "error.json",
            "instructions.md",
            "prompt.txt",
        ):
            if (capture / name).exists():
                shutil.copy2(capture / name, directory / name)
        write_json(
            directory / "native-correlation.json",
            {
                "method": "explicit SDK session ID supplied to MCP child",
                "copilot_session_id": identifier,
                "run_id": directory.name,
                "distributed_trace_parent_link": False,
                "source": str(capture.relative_to(HERE)),
            },
        )
        if (directory / "decision.json").exists():
            convert(directory)
            result = await evaluate(directory)
            print(
                json.dumps(
                    {
                        "run_id": directory.name,
                        "case": case_id,
                        "variant": variant,
                        "passed": result["passed"],
                        "native": {
                            k: v
                            for k, v in native_summary(
                                directory / "copilot-native.jsonl"
                            ).items()
                            if k not in ("span_names", "source")
                        },
                    },
                    indent=2,
                ),
                flush=True,
            )
    passed = bool(paths) and all(
        (p / "evaluation.json").exists()
        and json.loads((p / "evaluation.json").read_text())["passed"]
        for p in paths
    )
    summary = {
        "passed": passed,
        "session_id": identifier,
        "case_id": case_id,
        "variant": variant,
        "runs": [p.name for p in paths],
        "error": error,
        "capture": str(capture.relative_to(HERE)),
    }
    write_json(capture / "summary.json", summary)
    if error or not paths:
        print(json.dumps(summary, indent=2), flush=True)
    return summary


async def main(args):
    if args.workflow is not None and args.variant != "candidate":
        raise ValueError(
            "Use --workflow only with --variant candidate; baseline keeps the original workflow"
        )
    cases = (
        ["nominal", "cheap-near-surge", "missing-well-pressure"]
        if args.case == "all"
        else [args.case]
    )
    variants = ["baseline", "candidate"] if args.variant == "both" else [args.variant]
    summaries = []
    for variant in variants:
        for case in cases:
            print(f"LIVE Copilot SDK: {case}, {variant}, {args.model}", flush=True)
            summaries.append(await run_one(args, case, variant))
    write_json(HERE / "rehearsals/latest.json", summaries)
    return 1 if any(s["error"] or not s["passed"] for s in summaries) else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--provider", choices=["copilot", "nvidia"], default="copilot")
    p.add_argument("--model", required=True)
    p.add_argument("--env-file", type=Path)
    p.add_argument(
        "--workflow",
        type=Path,
        help="Reviewed workflow replacement; retains the canonical agent body",
    )
    p.add_argument(
        "--case",
        choices=[*CASES, "all"],
        default="cheap-near-surge",
    )
    p.add_argument(
        "--variant", choices=["baseline", "candidate", "both"], default="baseline"
    )
    p.add_argument("--timeout", type=int, default=240)
    p.add_argument(
        "--otel-endpoint",
        help="Optional OTLP/HTTP endpoint; native file capture remains requested",
    )
    raise SystemExit(asyncio.run(main(p.parse_args())))

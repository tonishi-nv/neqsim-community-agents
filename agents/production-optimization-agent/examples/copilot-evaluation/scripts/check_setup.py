"""Check local files and Python packages, without inference or credentials."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SKILLS = (
    "neqsim-separator-modelling",
    "neqsim-compressor-operating-window-check",
    "neqsim-compressor-power-screening",
    "neqsim-production-network-routing",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("workspace", "user"), default="workspace")
    parser.add_argument(
        "--environment", choices=(".venv", ".venv-basic"), default=".venv-basic"
    )
    args = parser.parse_args()
    exports = (
        HERE / ".github" if args.scope == "workspace" else Path.home() / ".copilot"
    )
    checks = {
        "Agent export": (
            exports / "agents/production-optimization-agent.agent.md"
        ).is_file()
    }
    for skill in SKILLS:
        checks[f"Skill instructions: {skill}"] = (
            exports / "skills" / skill / "SKILL.md"
        ).is_file()
    python = HERE / args.environment / "bin/python"
    checks["Demo Python environment"] = python.is_file()
    if python.is_file():
        # Import actual installed packages in the demo interpreter, not this process.
        for skill in SKILLS:
            module = {
                "neqsim-compressor-operating-window-check": "compressor_operating_window"
            }.get(skill, skill.removeprefix("neqsim-").replace("-", "_"))
            result = subprocess.run(
                [
                    str(python),
                    "-c",
                    "import importlib,sys; importlib.import_module(sys.argv[1])",
                    module,
                ],
                check=False,
                capture_output=True,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            checks[f"Python import: {module}"] = result.returncode == 0
    for label, passed in checks.items():
        print(f'{"PASS" if passed else "MISSING"}  {label}')
    print(f"Export directory: {exports}")
    print(
        "This checks local setup only. Copilot sign-in, agent discovery, endpoint compatibility, and tracing require a live UI check."
    )
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

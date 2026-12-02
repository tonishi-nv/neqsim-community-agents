"""Configure repository-root VS Code tasks and MCP for this optional example."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parents[3]


def read_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def configure_workspace():
    if not (REPO / "community-agents.yaml").is_file():
        raise ValueError(
            "Keep this example under agents/production-optimization-agent/examples/."
        )
    relative = HERE.relative_to(REPO).as_posix()
    workspace = "${workspaceFolder}/" + relative
    vscode = REPO / ".vscode"
    vscode.mkdir(exist_ok=True)
    mcp_path = vscode / "mcp.json"
    mcp = read_json(mcp_path, {})
    server = {
        "type": "stdio",
        "command": workspace + "/.venv/bin/python",
        "args": [workspace + "/scripts/mcp_server.py"],
        "env": {"DEMO_COPILOT_SURFACE": "vscode-copilot-mcp"},
    }
    existing = mcp.setdefault("servers", {}).get("engineering")
    legacy_server = {**server, "args": [workspace + "/mcp_server.py"]}
    if existing and existing not in (server, legacy_server):
        raise ValueError(
            "An unrelated engineering MCP server already exists; preserve it and resolve the name conflict."
        )
    mcp["servers"]["engineering"] = server
    plain_server = {
        "type": "stdio",
        "command": workspace + "/.venv-basic/bin/python",
        "args": [workspace + "/scripts/mcp_server.py", "--plain"],
        "env": {"DEMO_COPILOT_SURFACE": "vscode-copilot-mcp"},
    }
    existing_plain = mcp["servers"].get("engineering-plain")
    legacy_plain = {**plain_server, "args": [workspace + "/mcp_server.py", "--plain"]}
    if existing_plain and existing_plain not in (plain_server, legacy_plain):
        raise ValueError("An unrelated engineering-plain MCP server already exists.")
    mcp["servers"]["engineering-plain"] = plain_server
    (vscode / "mcp.json").write_text(json.dumps(mcp, indent=2) + "\n")
    tasks_path = vscode / "tasks.json"
    tasks = read_json(tasks_path, {"version": "2.0.0", "tasks": []})
    template = json.loads((HERE / "config/workspace-tasks.json").read_text())
    for key, identifier in [("tasks", "label"), ("inputs", "id")]:
        new = template.get(key, [])
        ids = {x[identifier] for x in new}
        tasks[key] = [x for x in tasks.get(key, []) if x[identifier] not in ids] + new
    tasks_path.write_text(json.dumps(tasks, indent=2) + "\n")
    # Keep generated environments and raw run logs out of the screen-sharing tree.
    # An existing user preference takes precedence.
    settings_path = vscode / "settings.json"
    if not settings_path.exists():
        settings_path.write_text(
            json.dumps({"explorer.excludeGitIgnore": True}, indent=2) + "\n"
        )
    # Generated model-facing exports are local, not new catalog agents.
    agents = REPO / ".github/agents"
    agents.mkdir(exist_ok=True)
    ignore = agents / ".gitignore"
    patterns = [
        "production-optimization-baseline.agent.md",
        "production-optimization-observed.agent.md",
        "production-optimization-observed-candidate.agent.md",
    ]
    lines = ignore.read_text().splitlines() if ignore.exists() else []
    ignore.write_text("\n".join(lines + [p for p in patterns if p not in lines]) + "\n")
    print(
        "Configured repository-root .vscode/mcp.json and tasks.json. Open the repository root in VS Code."
    )
    return agents


if __name__ == "__main__":
    configure_workspace()

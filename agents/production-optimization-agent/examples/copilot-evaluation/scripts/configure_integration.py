"""Generate local Copilot agent variants from the repository's canonical AGENT.md."""

import argparse
from pathlib import Path

import yaml
from configure_workspace import configure_workspace
from engineering import HERE, CommunityBundle


def agent_body(variant, workflow=None, study=False):
    bundle = CommunityBundle()
    body = bundle.definition.split("---", 2)[2].strip()
    selected = workflow or HERE / (
        "optimized-workflow.md" if variant == "candidate" else "tool-workflow.md"
    )
    body += "\n\n" + selected.read_text()
    if study:
        body += "\n\n" + (HERE / "study-adapter.md").read_text().format(variant=variant)
    return body


def configure(candidate=False, workflow=None):
    if workflow is not None and not candidate:
        raise ValueError("A workflow replacement requires --candidate")
    if workflow is not None:
        workflow = Path(workflow).resolve(strict=True)
    directory = configure_workspace()
    for variant in (("baseline", "candidate") if candidate else ("baseline",)):
        name = "production-optimization-observed" + (
            "-candidate" if variant == "candidate" else ""
        )
        metadata = {
            "name": name,
            "description": f"Public production screening with execution evidence ({variant}).",
            "tools": ["engineering/*"],
        }
        (directory / f"{name}.agent.md").write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + agent_body(
                variant, workflow if variant == "candidate" else None, study=True
            )
            + "\n"
        )
    print(
        "Generated requested instrumented exports in repository-root .github/agents. Reload VS Code."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate",
        action="store_true",
        help="Apply the reviewed candidate instruction addition",
    )
    parser.add_argument(
        "--workflow",
        type=Path,
        help="Reviewed Helix workflow replacement for the candidate export",
    )
    args = parser.parse_args()
    configure(candidate=args.candidate, workflow=args.workflow)

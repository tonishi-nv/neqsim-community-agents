"""Export the no-NVIDIA baseline agent; no Relay or Helix imports are required."""

import yaml
from configure_integration import agent_body
from configure_workspace import configure_workspace
from verify_baseline import verify


def configure():
    verify()
    directory = configure_workspace()
    metadata = {
        "name": "production-optimization-baseline",
        "description": "Ordinary public screening; no NVIDIA integration libraries.",
        "tools": ["engineering-plain/*"],
    }
    (directory / "production-optimization-baseline.agent.md").write_text(
        "---\n"
        + yaml.safe_dump(metadata, sort_keys=False)
        + "---\n\n"
        + agent_body("baseline", study=True)
        + "\n"
    )
    print(
        "Generated production-optimization-baseline. Use engineering-plain for the first run."
    )


if __name__ == "__main__":
    configure()

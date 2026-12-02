"""Verify that the initial demonstration environment has no NVIDIA integrations."""

import importlib.metadata
import sys


def verify():
    forbidden = ("nemo-", "nhx-", "nvidia-", "langchain-nvidia", "compass")
    installed = sorted(
        dist.metadata["Name"]
        for dist in importlib.metadata.distributions()
        if dist.metadata.get("Name", "").lower().replace("_", "-").startswith(forbidden)
    )
    loaded = sorted(
        name for name in sys.modules if name.startswith(("nemo_", "nhx_", "compass"))
    )
    if installed or loaded:
        raise RuntimeError(
            f"Baseline environment contains NVIDIA integrations: installed={installed}, loaded={loaded}"
        )
    print(
        "PASS: no NVIDIA integration packages installed or loaded in this baseline environment."
    )


if __name__ == "__main__":
    verify()

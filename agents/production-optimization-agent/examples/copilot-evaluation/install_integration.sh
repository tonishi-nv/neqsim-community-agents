#!/usr/bin/env bash
set -euo pipefail
DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ -x "$DEMO_DIR/.venv-basic/bin/python" ]] || { echo 'Run bash setup.sh and the no-NVIDIA baseline first.' >&2; exit 1; }
# Keep the initial environment free of the optional NVIDIA dependencies.
"$DEMO_DIR/.venv-basic/bin/python" -m venv "$DEMO_DIR/.venv"
"$DEMO_DIR/.venv/bin/python" -m pip install -r "$DEMO_DIR/requirements-integration.txt"
# The upstream setup already installed these public skill packages canonically.
for skill in neqsim-separator-modelling neqsim-compressor-operating-window-check neqsim-compressor-power-screening neqsim-production-network-routing; do
    source_dir="$HOME/.neqsim/skills/$skill"
    [[ -f "$source_dir/pyproject.toml" ]] || { echo "Missing installed skill: $skill. Run setup.sh." >&2; exit 1; }
    "$DEMO_DIR/.venv/bin/python" -m pip install "$source_dir"
done
"$DEMO_DIR/.venv/bin/python" "$DEMO_DIR/scripts/configure_integration.py"
"$DEMO_DIR/.venv/bin/python" "$DEMO_DIR/scripts/check_setup.py" --environment .venv
"$DEMO_DIR/.venv-basic/bin/python" "$DEMO_DIR/scripts/verify_baseline.py"
echo 'Relay/Helix installed separately. Rerun unchanged instructions with production-optimization-observed, then evaluate.'

#!/usr/bin/env bash
# Standalone bootstrap using the upstream NeqSim installer.
set -euo pipefail
DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NEQSIM_DIR="$DEMO_DIR/.deps/neqsim"
scope=workspace
plan=0
all_agents=0
while (($#)); do
    case "$1" in
        --scope) [[ $# -ge 2 ]] || { echo 'Missing --scope value' >&2; exit 2; }; scope="$2"; shift 2 ;;
        --plan) plan=1; shift ;;
        --all) all_agents=1; shift ;;
        -h|--help) echo 'Usage: bash setup.sh [--plan] [--scope workspace|user] [--all]'; exit 0 ;;
        *) echo "Unknown argument: $1" >&2; exit 2 ;;
    esac
done
[[ "$scope" == workspace || "$scope" == user ]] || { echo 'Scope must be workspace or user' >&2; exit 2; }
command -v git >/dev/null 2>&1 || { echo 'Git is required.' >&2; exit 1; }
if [[ -e "$NEQSIM_DIR" && ! -f "$NEQSIM_DIR/install.sh" ]]; then
    echo "Incomplete NeqSim checkout: $NEQSIM_DIR (install.sh missing)" >&2
    exit 1
fi
demo_python="${DEMO_PYTHON:-}"
if [[ -z "$demo_python" ]]; then
    for candidate in python3 python3.14 python3.13 python3.12 python3.11; do
        if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
            demo_python="$(command -v "$candidate")"
            break
        fi
    done
fi
if [[ -z "$demo_python" ]] || ! "$demo_python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    echo 'Python 3.11+ required. Install it or set DEMO_PYTHON=/path/to/python.' >&2
    exit 1
fi
run() {
    printf '+'; printf ' %q' "$@"; printf '\n'
    if [[ "$plan" == 0 ]]; then "$@"; fi
}
# Same --force behavior as upstream: refresh installed agent and required skills.
# Canonical ~/.neqsim storage is shared even when the VS Code export is local.
echo "Scope: $scope. Refreshes canonical ~/.neqsim packages and their selected VS Code exports."
echo 'The upstream installer may update shell PATH configuration. No inference calls are made.'
if [[ ! -d "$NEQSIM_DIR" ]]; then
    run mkdir -p "$DEMO_DIR/.deps"
    run git clone --depth 1 https://github.com/equinor/neqsim.git "$NEQSIM_DIR"
fi
run "$demo_python" -m venv "$DEMO_DIR/.venv-basic"
export VIRTUAL_ENV="$DEMO_DIR/.venv-basic"
export PATH="$VIRTUAL_ENV/bin:$PATH"
echo "Using demo virtual environment: $VIRTUAL_ENV"
run bash "$NEQSIM_DIR/install.sh"
cli=("$DEMO_DIR/.venv-basic/bin/python" -m neqsim_cli)
run "${cli[@]}" doctor --skip-jar
install_args=(agent install production-optimization-agent --source community --vscode --force --vscode-scope "$scope")
if [[ "$all_agents" == 1 ]]; then
    install_args=(agent install --all --source community --vscode --force --vscode-scope "$scope")
fi
if [[ "$scope" == workspace ]]; then
    install_args+=(--vscode-dir "$DEMO_DIR/.github/agents" --vscode-skills-dir "$DEMO_DIR/.github/skills")
fi
cd "$DEMO_DIR"
run "${cli[@]}" "${install_args[@]}"
run "${cli[@]}" agent doctor --target vscode --source community
run "$DEMO_DIR/.venv-basic/bin/python" -m pip install -r "$DEMO_DIR/requirements-baseline.txt"
run "$DEMO_DIR/.venv-basic/bin/python" "$DEMO_DIR/scripts/verify_baseline.py"
run "$DEMO_DIR/.venv-basic/bin/python" "$DEMO_DIR/scripts/configure_baseline.py"
run "$demo_python" "$DEMO_DIR/scripts/check_setup.py" --scope "$scope" --environment .venv-basic
if [[ "$plan" == 1 ]]; then
    echo 'Preview only: no installation or file writes performed.'
else
    echo 'Reload VS Code, select production-optimization-baseline in Chat, and start a fresh session.'
fi

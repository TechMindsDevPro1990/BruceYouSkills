#!/usr/bin/env zsh
set -euo pipefail

SCRIPT_DIR="${0:A:h}"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-$SCRIPT_DIR/.venv}"

if [[ ! -d "$VENV_DIR" ]]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

if grep -qEv '^\s*(#|$)' requirements.txt; then
  python -m pip install --disable-pip-version-check --retries 3 --timeout 120 -q -r requirements.txt
fi

python -m scripts.run_daily_scan "$@"

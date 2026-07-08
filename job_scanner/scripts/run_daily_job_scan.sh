#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_DIR"
mkdir -p output/jobs cache logs

if [[ "${INSTALL_DEPS:-0}" == "1" ]]; then
  python3 -m pip install -r requirements.txt
fi

python3 scripts/job_scanner.py "$@"

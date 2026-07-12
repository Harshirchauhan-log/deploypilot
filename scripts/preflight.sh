#!/usr/bin/env bash
set -euo pipefail

venv="${TMPDIR:-/tmp}/deploypilot-core-venv"
if [ ! -d "$venv" ]; then
  python3 -m venv "$venv"
fi

. "$venv/bin/activate"
python -m pip install -q pytest

python -m pytest

set +e
python -m deploypilot.cli \
  --results-dir tests/fixtures/bad-readiness-probe/deploypilot-results \
  --config tests/fixtures/bad-readiness-probe/deploypilot.yml \
  --no-comment
high_exit=$?
set -e
if [ "$high_exit" -ne 1 ]; then
  echo "expected bad-readiness fixture to exit 1, got $high_exit" >&2
  exit 1
fi

python -m deploypilot.cli \
  --results-dir tests/fixtures/medium-vuln/deploypilot-results \
  --config tests/fixtures/medium-vuln/deploypilot.yml \
  --no-comment

python - <<'PY'
import sys

sys.modules["yaml"] = None
from deploypilot.cli import main

raise SystemExit(main([
    "--results-dir", "tests/fixtures/medium-vuln/deploypilot-results",
    "--config", "tests/fixtures/medium-vuln/deploypilot.yml",
    "--no-comment",
]))
PY

rm -f deploypilot-report.md deploypilot-report.json
find . -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +

echo "DeployPilot preflight passed"

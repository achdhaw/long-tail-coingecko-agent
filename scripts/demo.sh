#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=src python3 -m longtail_agent "${1:-usd-coin}" --output examples/live-demo-output.md
cat examples/live-demo-output.md

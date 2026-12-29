#!/bin/bash
# Single local entry point, no credentials or network needed.
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in node python3 swift swiftc plutil; do
    command -v "$tool" >/dev/null || { echo "Missing tool: $tool" >&2; exit 2; }
done
for check in dashboard alarm margin diagnose; do
    node "Release/check-$check.cjs"
done
python3 Release/check-package-fixtures.py
python3 Release/preflight.py
bash Release/check-risk.sh
echo "Offline checks passed in ${SECONDS}s. Simulator and device not included."

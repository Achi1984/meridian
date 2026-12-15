#!/usr/bin/env bash
set -euo pipefail

GITHUB_WORKSPACE="${GITHUB_WORKSPACE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
EVIDENCE_BRANCH="${EVIDENCE_BRANCH:?EVIDENCE_BRANCH is required}"
COHORT_DIR="${COHORT_DIR:?COHORT_DIR is required}"
RUN_ID="${GITHUB_RUN_ID:?GITHUB_RUN_ID is required}-${GITHUB_RUN_ATTEMPT:?GITHUB_RUN_ATTEMPT is required}"
COVERAGE_DIR="${LOWVOL_COVERAGE_DIR:-/tmp/meridian-lowvol-v2-coverage}"
PROSPECTIVE_OUTPUT_DIR="${LOWVOL_PROSPECTIVE_OUTPUT_DIR:-/tmp/meridian-lowvol-v2-prospective-output}"
WRITER_ROOT="${LOWVOL_WRITER_ROOT:-/tmp/meridian-lowvol-v2-writer}"

mkdir -p "${WRITER_ROOT}/research" "${WRITER_ROOT}/scripts"
cp "${GITHUB_WORKSPACE}/research/low_volatility_rank_weighted_v2_coverage.py" "${WRITER_ROOT}/research/"
cp "${GITHUB_WORKSPACE}/research/LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json" "${WRITER_ROOT}/research/"
cp "${GITHUB_WORKSPACE}/scripts/lowvol-v2-weekly-coverage.py" "${WRITER_ROOT}/scripts/"

git -C "${GITHUB_WORKSPACE}" fetch origin "${EVIDENCE_BRANCH}"
python3 "${WRITER_ROOT}/scripts/lowvol-v2-weekly-coverage.py" \
  --repo "${GITHUB_WORKSPACE}" \
  --branch-ref "refs/remotes/origin/${EVIDENCE_BRANCH}" \
  --ledger-path "${COHORT_DIR}/weekly-coverage.json" \
  --pin-in "${COVERAGE_DIR}/ledger-pin.json"

cp "${COVERAGE_DIR}/weekly-coverage.json" /tmp/prospective-weekly-coverage.json
SNAPSHOT_READY=false
if [ -f "${PROSPECTIVE_OUTPUT_DIR}/snapshot-id.txt" ]; then
  SNAPSHOT_ID="$(cat "${PROSPECTIVE_OUTPUT_DIR}/snapshot-id.txt")"
  cp "${PROSPECTIVE_OUTPUT_DIR}/snapshot.json" /tmp/prospective-snapshot.json
  cp "${PROSPECTIVE_OUTPUT_DIR}/snapshot.md" /tmp/prospective-snapshot.md
  SNAPSHOT_READY=true
fi

git -C "${GITHUB_WORKSPACE}" checkout -B "${EVIDENCE_BRANCH}" \
  "refs/remotes/origin/${EVIDENCE_BRANCH}"

mkdir -p "${GITHUB_WORKSPACE}/${COHORT_DIR}"
cp /tmp/prospective-weekly-coverage.json \
  "${GITHUB_WORKSPACE}/${COHORT_DIR}/weekly-coverage.json"
if [ "${SNAPSHOT_READY}" = true ]; then
  if ! python3 - <<'PY'
import json, sys
from pathlib import Path
snapshot = json.loads(Path("/tmp/prospective-snapshot.json").read_text())
ledger = json.loads(Path("/tmp/prospective-weekly-coverage.json").read_text())
cutoff = int(snapshot["cutoff"])
if cutoff == int(ledger["prospectiveStart"]):
    eligible = ledger.get("boundaryStatus") == "COMPLETE"
else:
    eligible = cutoff - 7 * 24 * 60 * 60 * 1000 in ledger.get("eligibleWeekStarts", [])
if not eligible:
    Path("/tmp/meridian-lowvol-v2-coverage/snapshot-not-canonical.json").write_text(json.dumps({
        "status": "SNAPSHOT_NOT_CANONICAL",
        "cutoff": cutoff,
        "reason": "Final writer-side coverage check did not admit this observation.",
    }, indent=2) + "\n")
    sys.exit(3)
PY
  then
    SNAPSHOT_READY=false
  fi
fi
if [ "${SNAPSHOT_READY}" = true ]; then
  DIR="${GITHUB_WORKSPACE}/${COHORT_DIR}/snapshots"
  mkdir -p "${DIR}"
  JSON_PATH="${DIR}/${SNAPSHOT_ID}.json"
  MD_PATH="${DIR}/${SNAPSHOT_ID}.md"
  if [ -e "${JSON_PATH}" ] || [ -e "${MD_PATH}" ]; then
    echo "Canonical cohort snapshot ${SNAPSHOT_ID} already exists; immutable first snapshot preserved."
  else
    cp /tmp/prospective-snapshot.json "${JSON_PATH}"
    cp /tmp/prospective-snapshot.md "${MD_PATH}"
    cp /tmp/prospective-snapshot.json "${GITHUB_WORKSPACE}/${COHORT_DIR}/LATEST.json"
    cp /tmp/prospective-snapshot.md "${GITHUB_WORKSPACE}/${COHORT_DIR}/LATEST.md"
  fi
fi

git -C "${GITHUB_WORKSPACE}" config user.name "github-actions[bot]"
git -C "${GITHUB_WORKSPACE}" config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git -C "${GITHUB_WORKSPACE}" add "${COHORT_DIR}"
if git -C "${GITHUB_WORKSPACE}" diff --cached --quiet; then
  echo "No new coverage or snapshot records to publish."
  exit 0
fi
git -C "${GITHUB_WORKSPACE}" commit -m "LowVol V2 cohort weekly coverage ${GITHUB_RUN_ID}"

GATE_ARGS=(
  --ledger-in "${GITHUB_WORKSPACE}/${COHORT_DIR}/weekly-coverage.json"
  --run-id "${RUN_ID}"
  --publication-gate-out "${COVERAGE_DIR}/publication-gate.json"
)
if [ -n "${LOWVOL_TEST_PUBLICATION_NOW_MS:-}" ]; then
  GATE_ARGS+=(--publication-gate-now-ms "${LOWVOL_TEST_PUBLICATION_NOW_MS}")
fi
python3 "${WRITER_ROOT}/scripts/lowvol-v2-weekly-coverage.py" "${GATE_ARGS[@]}"
PUSH_TIMEOUT_SECONDS="$(python3 -c 'import json, sys; from pathlib import Path; print("{:.3f}".format(json.loads(Path(sys.argv[1]).read_text())["pushTimeoutMs"] / 1000))' "${COVERAGE_DIR}/publication-gate.json")"
timeout --signal=TERM --kill-after=1s "${PUSH_TIMEOUT_SECONDS}s" \
  git -C "${GITHUB_WORKSPACE}" push origin "HEAD:${EVIDENCE_BRANCH}"

#!/usr/bin/env python3
"""Prepare an immutable cohort-specific weekly coverage publication."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

from low_volatility_rank_weighted_v2_coverage import (  # noqa: E402
    load_cohort,
    prepare_ledger,
    write_json,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort", type=Path, default=ROOT / "research" / "LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--ledger-out", type=Path, required=True)
    parser.add_argument("--state-out", type=Path, required=True)
    args = parser.parse_args()

    cohort = load_cohort(args.cohort)
    manifest = json.loads(args.manifest.read_text())
    previous = (
        json.loads(args.previous.read_text())
        if args.previous and args.previous.exists() and args.previous.stat().st_size
        else None
    )
    ledger, state = prepare_ledger(cohort, previous, manifest, args.run_id)
    write_json(args.ledger_out, ledger)
    write_json(args.state_out, state)
    print(json.dumps(state, sort_keys=True))


if __name__ == "__main__":
    main()

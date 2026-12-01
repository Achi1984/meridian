#!/usr/bin/env python3
"""Prepare an immutable cohort-specific weekly coverage publication."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

from low_volatility_rank_weighted_v2_coverage import (  # noqa: E402
    load_cohort,
    pin_ledger,
    publication_push_gate,
    prepare_ledger,
    verify_ledger_pin,
    write_json,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort", type=Path, default=ROOT / "research" / "LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--ledger-out", type=Path)
    parser.add_argument("--state-out", type=Path)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--branch-ref")
    parser.add_argument("--ledger-path")
    parser.add_argument("--ledger-in", type=Path)
    parser.add_argument("--pin-in", type=Path)
    parser.add_argument("--pin-out", type=Path)
    parser.add_argument("--previous-out", type=Path)
    parser.add_argument("--publication-gate-out", type=Path)
    parser.add_argument("--publication-gate-now-ms", type=int)
    args = parser.parse_args()

    cohort = load_cohort(args.cohort)
    if args.publication_gate_out:
        if not args.ledger_in or not args.run_id:
            parser.error("--publication-gate-out requires --ledger-in and --run-id")
        try:
            ledger = json.loads(args.ledger_in.read_text())
            gate = publication_push_gate(
                ledger,
                args.run_id,
                cohort,
                now=args.publication_gate_now_ms,
            )
        except (OSError, ValueError) as exc:
            write_json(args.publication_gate_out, {
                "status": "BLOCKED",
                "publicationGateAt": int(time.time() * 1000),
                "runId": str(args.run_id),
                "error": str(exc),
            })
            raise
        write_json(args.publication_gate_out, gate)
        print(json.dumps(gate, sort_keys=True))
        return

    if args.branch_ref:
        if not args.ledger_path:
            parser.error("--branch-ref requires --ledger-path")
        pin = pin_ledger(args.repo, args.branch_ref, args.ledger_path, cohort)
        if args.pin_in:
            expected = json.loads(args.pin_in.read_text())
            verify_ledger_pin(
                args.repo,
                args.branch_ref,
                args.ledger_path,
                cohort,
                expected,
            )
        if args.pin_out:
            write_json(args.pin_out, {k: v for k, v in pin.items() if k != "ledger"})
        if args.previous_out:
            args.previous_out.unlink(missing_ok=True)
            if pin["ledger"] is not None:
                write_json(args.previous_out, pin["ledger"])
        print(json.dumps({k: v for k, v in pin.items() if k != "ledger"}, sort_keys=True))
        return

    if not all((args.manifest, args.run_id, args.ledger_out, args.state_out)):
        parser.error("--manifest, --run-id, --ledger-out and --state-out are required for ledger preparation")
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

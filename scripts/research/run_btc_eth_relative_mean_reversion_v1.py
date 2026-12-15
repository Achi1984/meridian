#!/usr/bin/env python3
"""Replay a local BTC/ETH four-hour bundle; never fetches market data."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))

from btc_eth_relative_mean_reversion_v1 import RULESET, replay


DEFAULT_INPUT = Path(
    os.environ.get(
        "BTC_ETH_MR_V1_INPUT",
        "/tmp/meridian-btc-eth-relative-mean-reversion-v1/input.json",
    )
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args()
    if not args.input.is_file():
        result = {
            "ruleset": RULESET,
            "status": "INCONCLUSIVE_MISSING_INPUTS",
            "missingFiles": [str(args.input)],
            "missingInputs": [
                "candles.BTC-USDT",
                "candles.ETH-USDT",
                "funding.BTC-USDT",
                "funding.ETH-USDT",
                "fundingCoverage.BTC-USDT",
                "fundingCoverage.ETH-USDT",
            ],
            "actualQuoteData": "not supplied; explicit candle-open proxy fills are used",
            "executionImpact": False,
            "venueOrders": False,
            "collection": False,
            "scheduling": False,
        }
        print(json.dumps(result, indent=2, allow_nan=False))
        return 2
    raw = args.input.read_bytes()
    result = replay(json.loads(raw))
    result["inputFile"] = str(args.input)
    result["inputSha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Write a public OKX candle-proxy input for the frozen BTC/ETH replay."""
import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from btc_eth_relative_mean_reversion_v1 import ASSETS, BAR_MS, EVALUATION_START_MS, EVALUATION_END_MS, VOLUME_LOOKBACK_BARS


def public_page(instrument, cursor):
    params = urlencode(dict(instId=instrument, bar="4H", limit=100, after=cursor))
    url = "https://www.okx.com/api/v5/market/history-candles?" + params
    request = Request(url, headers={"User-Agent": "Meridian-public-paper-research"})
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                data = json.load(response)
            if data["code"] != "0":
                raise ValueError(f"Venue error {data['code']}")
            return data["data"]
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def candles(asset, fetch=public_page):
    first = EVALUATION_START_MS - (VOLUME_LOOKBACK_BARS + 1) * BAR_MS
    bars = {}
    # Use nonoverlapping fixed requests so coverage gaps remain explicit.
    for cursor in range(EVALUATION_END_MS, first, -100 * BAR_MS):
        lower = max(first, cursor - 100 * BAR_MS)
        for row in fetch(asset + "-SWAP", cursor):
            stamp = int(row[0])
            if not lower <= stamp < cursor or row[8] != "1":
                continue
            if stamp % BAR_MS or stamp in bars:
                raise ValueError(f"Invalid candle timestamp {asset} {stamp}")
            bars[stamp] = dict(openTime=stamp, open=float(row[1]), close=float(row[4]),
                               quoteVolume=float(row[7]), closed=True)
    return [bars[stamp] for stamp in sorted(bars)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    bundle = {
        "candles": {asset: candles(asset) for asset in ASSETS},
        "funding": {asset: [] for asset in ASSETS},
        "fundingCoverage": {asset: {"complete": False, "source": "OKX published rates without event marks"} for asset in ASSETS},
    }
    args.output.write_text(json.dumps(bundle, separators=(",", ":")))


if __name__ == "__main__":
    main()

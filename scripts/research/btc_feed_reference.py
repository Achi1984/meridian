"""Publish exchange BTC H1 candles so the Cubrik BTC/USDT:USDT feed can be matched to a venue.

The Cubrik BTC H1 agent may only book fills once its feed is shown to equal one
venue's candles. This writes the latest closed 1h candles from Binance USD-M and
OKX swap side by side; `match` compares them with Cubrik rows.
"""
import argparse
import json
from pathlib import Path
import time
import urllib.request

HOUR = 3_600_000
SOURCES = {
    "binance_usdm": "https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1h&limit={n}",
    "okx_swap": "https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT-SWAP&bar=1H&limit={n}",
}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "meridian-paper"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def closed_rows(name, payload, now_ms):
    rows = payload["data"] if name == "okx_swap" else payload
    out = {}
    for r in rows:
        t = int(r[0])
        if t + HOUR <= now_ms:
            out[t] = [float(x) for x in r[1:5]]
    return out


def match(reference, cubrik, tolerance=0.0):
    """reference/cubrik: {open_ms: [o,h,l,c]} -> per-venue count of equal and differing bars."""
    result = {}
    for venue, rows in reference.items():
        common = sorted(set(rows) & set(cubrik))
        diff = [t for t in common
                if any(abs(a - b) > tolerance for a, b in zip(rows[t], cubrik[t]))]
        result[venue] = dict(compared=len(common), equal=len(common) - len(diff), differing=diff[:10])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bars", type=int, default=48)
    args = parser.parse_args()
    now = time.time_ns() // 1_000_000
    out = dict(generatedMs=now, venues={}, errors={})
    for name, url in SOURCES.items():
        try:
            rows = closed_rows(name, fetch(url.format(n=args.bars + 1)), now)
            out["venues"][name] = {str(t): v for t, v in sorted(rows.items())}
        except Exception as exc:  # A blocked venue is reported, never filled in.
            out["errors"][name] = f"{type(exc).__name__}: {exc}"[:200]
    args.output.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(json.dumps({k: len(v) for k, v in out["venues"].items()}), json.dumps(out["errors"]))

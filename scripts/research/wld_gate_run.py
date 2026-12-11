"""Historical WLD paper gate with frozen UTC window and public OKX inputs."""
import argparse
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

from okx_rejection_paper import read
from wld_gate_replay import WARMUP, replay
from xrp_confirmation_forward import history

SYMBOL = "WLD-USDT-SWAP"
HALF_HOUR = 1_800_000
EIGHT_HOURS = 16 * HALF_HOUR
DAY = 48 * HALF_HOUR
END = int(datetime(2026, 12, 11, tzinfo=timezone.utc).timestamp() * 1000)
START = END - 60 * DAY


def iso(stamp):
    return datetime.fromtimestamp(stamp / 1000, timezone.utc).isoformat()


def completed_bars(begin, end):
    rows = history("market/history-candles", begin, end, lambda r: int(r[0]),
                   symbol=SYMBOL, bar="30m")
    candles = {}
    for row in rows:
        stamp = int(row[0])
        if len(row) != 9 or row[8] != "1":
            continue
        if stamp % HALF_HOUR or stamp in candles:
            raise ValueError(f"Duplicate or misaligned candle at {iso(stamp)}")
        # For OKX swaps, volCcy is base currency; vol is number of contracts.
        prices = list(map(float, row[1:5]))
        volume = float(row[6])
        opening, high, low, close = prices
        if (not all(math.isfinite(x) for x in [*prices, volume]) or volume < 0
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError(f"Invalid confirmed OHLCV at {iso(stamp)}")
        candles[stamp] = [stamp, *prices, volume]
    for stamp in range(begin, end, HALF_HOUR):
        if stamp not in candles:
            raise ValueError(f"Missing completed {SYMBOL} 30m candle at {iso(stamp)}")
    return [candles[t] for t in range(begin, end, HALF_HOUR)]


def realized_funding(begin, end):
    # Include the following UTC midnight settlement as a coverage anchor only.
    rows = history("public/funding-rate-history", begin, end + 1,
                   lambda r: int(r["fundingTime"]), symbol=SYMBOL)
    rates = {}
    for row in rows:
        stamp = int(row["fundingTime"])
        rate = float(row["realizedRate"])
        if (row["instId"] != SYMBOL or stamp in rates or stamp % HALF_HOUR
                or not math.isfinite(rate) or abs(rate) >= 1):
            raise ValueError(f"Invalid funding settlement at {iso(stamp)}")
        rates[stamp] = rate
    # OKX swaps settle on the regular 8h UTC anchors and may add more events.
    for stamp in range(begin + (-begin % EIGHT_HOURS), end + 1, EIGHT_HOURS):
        if stamp not in rates:
            raise ValueError(f"Missing realized funding rate at {iso(stamp)}")
    events = {}
    for stamp, rate in sorted(rates.items()):
        if stamp == end:
            continue
        rows = read("market/history-mark-price-candles", instId=SYMBOL, bar="1m",
                    after=stamp + 60_000, limit=2)
        mark = next((float(r[1]) for r in rows if int(r[0]) == stamp and r[-1] == "1"), None)
        if mark is None or not math.isfinite(mark) or mark <= 0:
            raise ValueError(f"Missing completed opening mark at {iso(stamp)}")
        events[stamp] = (rate, mark)
        time.sleep(0.12)  # Below OKX's per-IP 20 requests / 2 seconds.
    return events


def run():
    bars = completed_bars(START - WARMUP * HALF_HOUR, END)
    events = realized_funding(START, END)
    # Canonical exchange inputs and digest allow independent recomputation.
    payload = {"bars": bars, "funding": [[t, *events[t]] for t in sorted(events)]}
    raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
    report = replay(bars, events, START, END)
    report["market_data"] = {
        "instrument": SYMBOL,
        "source": "OKX public history-candles, funding-rate-history, history-mark-price-candles",
        "period_start_utc": iso(START),
        "period_end_utc_exclusive": iso(END),
        "closed_bars": (END - START) // HALF_HOUR,
        "warmup_bars": WARMUP,
        "volume_unit": "base WLD (volCcy)",
        "funding_events": len(events),
        "funding_notional_price": "1m opening mark at settlement (paper approximation)",
        "inputs_sha256": hashlib.sha256(raw).hexdigest(),
    }
    return report, raw


def summary(report):
    data = report["market_data"]
    lines = [
        f'### Historical paper comparison · {data["instrument"]}',
        f'{data["period_start_utc"]} to {data["period_end_utc_exclusive"]} (exclusive).',
        '',
        '| Variant | Trades | Wins | Net USDT | Net excluding up to 3 winners | Winners removed | Max. drawdown | Fees | Slippage | Funding paid |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for name in ("baseline", "filtered"):
        a = report["accounts"][name]
        lines.append(f'| {name} | {a["trades"]} | {a["wins"]} | {a["net"]:.2f} | '
                     f'{a["net_ex_top3"]:.2f} | {a["winners_removed"]} | {a["drawdown_pct"]:.2f}% | {a["fees"]:.2f} | '
                     f'{a["slippage"]:.2f} | {a["funding_paid"]:+.2f} |')
    failed = sum(not signal["approved"] for signal in report["signals"])
    lines.extend(["", f'All signals failing gate: {failed}; filtered entry decisions explicitly rejected: {report["rejected_count"]}. '
                  f'Baseline trades taken on a failed gate: {report["rejected_baseline_trades"]}, '
                  f'net {report["rejected_baseline_net"]:+.2f} USDT.', 
                  f'Bars: {data["closed_bars"]} plus {data["warmup_bars"]} warmup. '
                  f'Realized funding events: {data["funding_events"]}.'])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    options = parser.parse_args()
    result, raw = run()
    options.output.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    options.inputs.write_bytes(raw)
    options.summary.write_text(summary(result))

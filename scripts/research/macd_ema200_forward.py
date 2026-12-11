"""Forward public OKX BTC-USDT-SWAP 15m candles and realized funding into the A/B trial."""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from macd_ema200 import advance, attribution, initial
from xrp_confirmation_forward import history, settled_funding

SYMBOL = "BTC-USDT-SWAP"
STEP = 15 * 60 * 1000


def clock_ms():
    return time.time_ns() // 1_000_000


def timestamp_ms(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def run(previous, clock=clock_ms):
    end = clock() // STEP * STEP
    state = previous if previous is not None else initial(end + STEP)
    begin = state["next_ms"]
    if begin >= end:
        return state
    rows = history("market/history-candles", begin, end, lambda r: int(r[0]),
                   symbol=SYMBOL, bar="15m")
    candles = {int(r[0]): [int(r[0]), *map(float, r[1:5])] for r in rows if r[-1] == "1"}
    bars = []
    for stamp in range(begin, end, STEP):
        if stamp not in candles:
            raise ValueError(f"Missing completed BTC 15m candle at {timestamp_ms(stamp)}")
        bars.append(candles[stamp])
    funding, expected = settled_funding(max(begin, state["start_ms"]), end,
                                       state.get("expected_funding_ms", []), symbol=SYMBOL)
    received = clock()
    advance(state, bars, funding, received)
    state["expected_funding_ms"] = expected
    state["observed_ms"] = received
    state["comparison"] = attribution(state)
    state["instrument"] = SYMBOL
    state["funding_basis"] = "Realized OKX rate at the confirmed opening 1m mark (paper approximation)"
    return state


def summary(state):
    lines = [
        f'### {SYMBOL} · MACD 15m / EMA200 1h · Paper',
        '',
        f'Start: {timestamp_ms(state["start_ms"])}. Completed data through {timestamp_ms(state["next_ms"])}.',
        '',
        '| Variant | Marked equity (USDT) | Max. drawdown | Closed trades |',
        '| --- | ---: | ---: | ---: |',
    ]
    for name in ("baseline", "filtered"):
        account = state["accounts"][name]
        lines.append(f'| {name} | {account["equity"]:.2f} | {account["drawdown_pct"]:.2f}% | {account["trades"]} |')
    comparison = state["comparison"]
    lines.extend(["", f'Closed trades rejected by EMA200: {comparison["closed_rejected"]}. '
                  f'Missed winners: {comparison["missed_winners"]}. '
                  f'Avoided losers: {comparison["avoided_losers"]}. '
                  f'Open baseline trades rejected by EMA200: {comparison["open_rejected"]}.',
                  f'Realized net PnL difference (filtered minus baseline): '
                  f'{comparison["realized_net_delta"]:+.2f} USDT.'])
    return '\n'.join(lines) + '\n'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(args.previous.read_text()) if args.previous else None
    state = run(prior)
    args.output.write_text(json.dumps(state, allow_nan=False, separators=(",", ":")) + "\n")
    args.summary.write_text(summary(state))

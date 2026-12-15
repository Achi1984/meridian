"""Build the WLD_SOURCE_DATA block for the Cubrik WLD 30m paper agent.

The Cubrik agent cannot fetch OKX itself. It recomputes its own ledger from the
confirmed bars and funding settlements in this block, then compares the result
with the Meridian reference. The block is rebuilt in full every time, so the
agent needs no carried checkpoint and a stale block is visible by its timestamp.
"""
import argparse
import hashlib
import json
from pathlib import Path

from wld_gate_replay import CHANNEL, STEP
from wld_gate_run import SYMBOL, completed_bars, iso
from xrp_confirmation_forward import settled_funding

# Cubrik instructions are limited to 32,000 characters including the rule text.
MAX_CHARS = 24_000


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def reference(forward):
    a = forward["accounts"]["baseline"]
    trades = [dict(signalUTC=iso(t["signal_ms"]), side=t["side"], entryUTC=iso(t["entry_ms"]),
                   exitBarUTC=iso(t["exit_bar_ms"]), entryFill=t["entry_fill"],
                   exitFill=t["exit_fill"], reason=t["reason"], net=round(t["net"], 6))
              for t in a["ledger"]]
    p = a["position"]
    position = None if p is None else dict(side=p["side"], entryUTC=iso(p["entryAt"]),
                                            entryFill=p["entryFill"], stop=p["stop"],
                                            target=p["target"])
    return dict(throughExclusiveUTC=iso(forward["next_ms"]), signals=forward["signals"],
                trades=trades, realizedNet=round(a["net"], 6), position=position,
                pending=forward["pending"])


def build(forward, bars, funding):
    start, end = forward["start_ms"], forward["next_ms"]
    first = start - CHANNEL * STEP
    rows = [[b[0], *b[1:5]] for b in bars]
    if not rows or rows[0][0] != first or rows[-1][0] != end - STEP or any(
        r[0] != first + i * STEP for i, r in enumerate(rows)
    ):
        raise ValueError("Incomplete WLD bar history for Cubrik source block")
    settlements = [dict(utc=iso(ts), ts=ts, realizedRate=repr(rate), confirmed1mOpen=repr(mark))
                   for ts, (rate, mark) in sorted(funding.items()) if start <= ts < end]
    block = dict(exchange="OKX", instId=SYMBOL, barIntervalMs=STEP, barConfirm="1",
                 startUTC=iso(start), firstBarUTC=iso(first), throughExclusiveUTC=iso(end),
                 throughExclusive=end, bars=rows,
                 barsSha256=hashlib.sha256(encode(rows).encode()).hexdigest(),
                 settlements=settlements, meridianReference=reference(forward),
                 note="bars are [openMs,open,high,low,close], confirmed only; "
                      "recompute the full ledger from startUTC each run")
    text = encode(block)
    if len(text) > MAX_CHARS:
        raise ValueError(f"Cubrik source block too large: {len(text)} characters")
    return block


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forward", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    state = json.loads(args.forward.read_text())
    begin, stop = state["start_ms"], state["next_ms"]
    candles = completed_bars(begin - CHANNEL * STEP, stop)
    rates, _ = settled_funding(begin, stop, [], symbol=SYMBOL)
    args.output.write_text(encode(build(state, candles, rates)) + "\n")

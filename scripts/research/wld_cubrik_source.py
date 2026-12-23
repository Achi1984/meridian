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


def archive(forward, bars, funding):
    """Full JSON file on GitHub, never a single Cubrik instruction."""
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
    encode(block)  # Reject non-finite numeric values before publication.
    return block


def build(forward, bars, funding):
    """Single-instruction callers retain the original fail-closed limit."""
    block = archive(forward, bars, funding)
    text = encode(block)
    if len(text) > MAX_CHARS:
        raise ValueError(f"Cubrik source block too large: {len(text)} characters")
    return block


def pages(block):
    """Lossless transport for a reader that explicitly reassembles all parts."""
    raw = encode(block)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    width = MAX_CHARS - 128
    count = (len(raw) + width - 1) // width
    for i in range(count):
        page = f"WLD1 {digest} {i+1}/{count}\n" + raw[i*width:(i+1)*width]
        if len(page) > MAX_CHARS:
            raise ValueError("Page overflow")
        yield page


def reassemble(parts):
    parts = list(parts)
    if not parts:
        raise ValueError("Missing source")
    digest = parts[0].partition("\n")[0].split()[1] if parts[0].startswith("WLD1 ") and len(parts[0].split()) >= 2 else ""
    payload = []
    for i, part in enumerate(parts, 1):
        header, sep, body = part.partition("\n")
        if (len(part) > MAX_CHARS or not sep or not body or
                header != f"WLD1 {digest} {i}/{len(parts)}"):
            raise ValueError("Missing, mixed, or out-of-order WLD page")
        payload.append(body)
    raw = "".join(payload)
    if digest != hashlib.sha256(raw.encode()).hexdigest():
        raise ValueError("Corrupt WLD source")
    return json.loads(raw)


def publish(path, state, bars, rates):
    block = archive(state, bars, rates)
    parts = list(pages(block))
    if reassemble(parts) != block:
        raise ValueError("WLD transport round trip failed")
    raw = encode(block)
    if len(raw) >= 900000:
        raise ValueError("WLD archive approaching GitHub Contents read limit")
    path.write_text(raw + "\n")
    print(f"WLD full JSON: {len(raw)} chars, {len(parts)} Cubrik transport page(s)")
    if len(parts) > 1:
        print("::warning::WLD archive exceeds one instruction. Reassemble all pages before use.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forward", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    state = json.loads(args.forward.read_text())
    begin, stop = state["start_ms"], state["next_ms"]
    candles = completed_bars(begin - CHANNEL * STEP, stop)
    rates, _ = settled_funding(begin, stop, [], symbol=SYMBOL)
    publish(args.output, state, candles, rates)

"""Compare the fixed Fib exit to a fourth-bar loss check on chronological spot candles.

Run: python fib_time_exit_replay.py 15m kraken_rows.json
Alternatively pass a sequence of BTCUSDT-15m monthly Binance ZIP archives.
"""
import argparse
import csv
from io import TextIOWrapper
from zipfile import ZipFile
import json
from pathlib import Path

from okx_fib_demo import D, FRAMES, mark_paper, signal


def archive_bars(paths, frame):
    """Aggregate complete UTC bars from the Binance 15-minute spot archives."""
    quarters = []
    for path in sorted(paths):
        with ZipFile(path) as archive:
            name, = archive.namelist()
            if not name.startswith("BTCUSDT-15m-") or not name.endswith(".csv"):
                raise ValueError("Expected a BTCUSDT-15m archive")
            with archive.open(name) as stream:
                for row in csv.reader(TextIOWrapper(stream)):
                    stamp = int(row[0])
                    # Spot archives switched from milliseconds to microseconds in 2025.
                    if stamp >= 10**15:
                        stamp //= 1000
                    quarters.append((stamp, *map(D, row[1:5])))
    step = 900000
    if any(b[0]-a[0] != step for a,b in zip(quarters,quarters[1:])):
        raise ValueError("Discontinuous 15-minute archives")
    count = FRAMES[frame]//15
    result = []
    for i, row in enumerate(quarters):
        if row[0] % (count*step) == 0 and i+count <= len(quarters):
            group = quarters[i:i+count]
            result.append((row[0],row[1],max(b[2] for b in group),
                           min(b[3] for b in group),group[-1][4]))
    return result


def compare(bars, frame, tick):
    interval = FRAMES[frame] * 60000
    if (len(bars) < 52 or any(b[0]-a[0] != interval for a,b in zip(bars,bars[1:]))
            or any(not 0 < low <= min(o,c) <= max(o,c) <= high for _,o,high,low,c in bars)):
        raise ValueError("Expected contiguous closed OHLC candles")
    results = [dict(pairs=0, early=0, improved=0, worse=0, baseline=D(0), variant=D(0))
               for _ in range(2)]
    trade = None
    cross_boundary = 0
    for i, bar in enumerate(bars):
        half = int(i >= len(bars)//2)
        if trade and trade["state"] == "open":
            mark_paper(trade, [bar], interval)
            if trade["state"] == "closed":
                if half == start_half:
                    result = results[half]
                    net = D(trade["net"])
                    timed = trade["fourBarExit"]
                    alt = D(timed["net"])
                    result["pairs"] += 1
                    result["early"] += int(timed.get("early",False))
                    result["improved"] += int(alt > net)
                    result["worse"] += int(alt < net)
                    result["baseline"] += net
                    result["variant"] += alt
                else:
                    cross_boundary += 1
        if i >= 25 and (not trade or trade["state"] != "open"):
            setup = signal(bars[i-25:i+1], tick)
            if setup:
                trade = dict(**setup, state="open", bar=bar[0], next=bar[0]+interval,
                             fourBarExit={"state":"open"})
                start_half = half
    return dict(frame=frame, bars=len(bars), firstBar=bars[0][0], lastBar=bars[-1][0],
                halves=results, crossBoundary=cross_boundary,
                openAtEnd=int(bool(trade and trade["state"] == "open")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("frame", choices=FRAMES)
    cli.add_argument("inputs", nargs="+", type=Path)
    args = cli.parse_args()
    if all(path.suffix == ".zip" for path in args.inputs):
        bars = archive_bars(args.inputs, args.frame)
        tick = D("0.01")
    elif len(args.inputs) == 1:
        rows = json.loads(args.inputs[0].read_text())
        bars = [(int(r[0])*1000, *map(D, r[1:5])) for r in rows[:-1]]
        tick = D("0.1")
    else:
        cli.error("Pass one Kraken row array or consecutive Binance monthly ZIP archives")
    print(json.dumps(compare(bars, args.frame, tick), default=str, indent=2))

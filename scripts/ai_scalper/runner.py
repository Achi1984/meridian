"""One session per output directory. Public market data only."""

import argparse
import asyncio
import json
import time
from contextlib import aclosing
from pathlib import Path

from engine import Arena


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(data, allow_nan=False, ensure_ascii=False), encoding="utf-8"
    )
    temp.replace(path)


async def batches():
    from feed import stream

    group = []
    async with aclosing(stream()) as events:
        async for event in events:
            group.append(event)
            if len(group) == 3:
                if abs(time.time() - group[0]["ts"]) > 3:
                    raise ValueError("clock skew")
                yield group
                group = []
    raise RuntimeError("feed ended")


async def replay(path):
    with path.open() as tape:
        for line in tape:
            yield json.loads(line)


async def run(folder, source=None, seconds=0):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "index.html").write_bytes(
        Path(__file__).with_name("index.html").read_bytes()
    )
    arena = Arena()
    mode = "replay" if source else "paper"
    snapshot = folder / "status.json"
    report = None
    with (
        (folder / "ticks.jsonl").open("x") as ticks,
        (folder / "trades.jsonl").open("x") as trades,
    ):
        try:
            iterator = replay(source) if source else batches()
            count = 0
            async with aclosing(iterator):
                async for group in iterator:
                    before = len(arena.log)
                    arena.tick(group)
                    ticks.write(
                        json.dumps(group, separators=(",", ":"), allow_nan=False) + "\n"
                    )
                    for t in arena.log[before:]:
                        trades.write(json.dumps(t) + "\n")
                    if len(arena.log) > 100:
                        del arena.log[:-20]
                    report = arena.report(mode)
                    count += 1
                    if not source or count % 500 == 0:
                        ticks.flush()
                        trades.flush()
                        save(snapshot, report)
                    if seconds and count >= seconds:
                        break
            if report is None:
                raise ValueError("empty session")
        except BaseException as exc:
            if report is None:
                report = Arena().report(mode)
                report["asof"] = int(time.time())
            for b in report["bots"]:
                b["state"] = "Datenstopp"
            report["error"] = type(exc).__name__ + ": " + str(exc)[:180]
            save(snapshot, report)
            raise
        report["ended"] = True
        for b in report["bots"]:
            b["state"] = "Beendet · " + b["state"]
        save(snapshot, report)
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--seconds", type=int, default=0)
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("negative duration")
    print(
        json.dumps(asyncio.run(run(args.folder, args.replay, args.seconds)), indent=2)
    )

"""Offline-only paired replay on fixed stored maker tape. No long read lock."""
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from maker_depth import PairedMaker


def replay(path, start, end):
    m = PairedMaker()
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        for t in range(start,end+1,60):
            rows = db.execute("SELECT ts,batch FROM ticks WHERE ts BETWEEN ? AND ? ORDER BY ts",
                              (t,min(t+59,end))).fetchall()
            for ts, raw in rows:
                if m.start is None and ts != start:
                    raise ValueError("first tick missing")
                events = json.loads(raw)
                if any(e["ts"] != ts or not {"buyHigh","sellLow","bookMs","executionReady"} <= e.keys()
                       for e in events):
                    raise ValueError("incompatible tape")
                m.observe(events)
                if m.depth_test.halted:
                    raise ValueError("stopped")
    if m.asof != end:
        raise ValueError("last tick missing")
    result = m.summary()
    result.pop("takerNet")
    result.pop("takerTrades")
    return result


if __name__ == "__main__":
    import os, sys
    os.nice(10)
    print(json.dumps(replay(sys.argv[1],int(sys.argv[2]),int(sys.argv[3])),allow_nan=False))

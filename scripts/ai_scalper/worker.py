"""Northflank: private worker on a dedicated persistent volume."""

import asyncio
import json
import os
import time
from pathlib import Path

from forward import Forward
from service import Ledger, serve
from status_api import status_server

# Reserve before use. Application guard, not a provider billing cap.
LIMIT = 4_000_000_000
BLOCK = 4_000_000


def transmitted():
    rows = Path("/proc/net/dev").read_text().splitlines()[2:]
    return sum(
        int(line.split(":")[1].split()[8])
        for line in rows
        if line.split(":")[0].strip() != "lo"
    )


class Guard:
    def __init__(self, db):
        self.db = db
        self.month = None
        self.left = 0
        self.last = 0
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS budget(month TEXT PRIMARY KEY, reserved INTEGER NOT NULL)"
            )

    def allow(self, month, tx):
        if month != self.month:
            self.month = month
            self.left = 0
            self.last = tx
        if tx < self.last:
            raise RuntimeError("interface counter reset")
        self.left -= tx - self.last
        self.last = tx
        if self.left < 65536:
            amount = max(BLOCK, 65536 - self.left)
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO budget VALUES(?,0)", (month,))
                if not self.db.execute(
                    "UPDATE budget SET reserved=reserved+? WHERE month=? AND reserved+?<=?",
                    (amount, month, amount, LIMIT),
                ).rowcount:
                    return False
            self.left += amount
        return True


async def run(db):
    guard = Guard(db.db)
    from sentinel import Sentinel
    from maker_depth import PairedMaker

    observer = Forward(db.path)
    db.sentinel = Sentinel()
    db.maker = PairedMaker()
    task = None
    last = None
    first_seen = False
    try:
        while True:
            if task and task.done():
                task.result()
                raise RuntimeError("unexpected worker exit")
            ok = guard.allow(time.strftime("%Y-%m", time.gmtime()), transmitted())
            if not ok and task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                task = None
                db.publish("Netzwerkbudget")
            if ok and not task:
                task = asyncio.create_task(serve(db, observer=observer))
            now = time.time()
            if (
                last is None
                or now - last >= 60
                or (not first_seen and db.arena.count > 0)
            ):
                a = db.arena
                print(
                    json.dumps(
                        {
                            "mode": "paper",
                            "network": ok,
                            "asof": a.ts,
                            "seconds": a.count,
                            "gaps": db.gaps,
                            "gapStats": db.gap_stats(),
                            "depth": (db.maker_status() or {}).get("depth"),
                            "makerChecks": dict(db.maker.checks) if db.maker else {},
                            "makerWindows": {s:len(h) for s,h in db.maker.hist.items()} if db.maker else {},
                            "observationOnly": db.maker.observed_only if db.maker else {},
                            "maker": {k:v for k,v in (db.maker_status() or {}).items()
                                      if k in ("asof","state","window","orders","filled","trades","expired","cancelled","net","takerNet")},
                            "sentinel": {k: v for k, v in (db.sentinel_status() or {}).items()
                                         if k in ("asof", "state", "window", "signals", "vetoes", "net")},
                            "bots": [
                                {
                                    "id": b.id,
                                    "valid": b.model.n,
                                    "equity": round(b.equity, 4),
                                    "position": b.pos and b.pos["symbol"],
                                }
                                for b in a.bots
                            ],
                        }
                    )
                )
                if last is None or not first_seen or int(now // 600) != int(last // 600):
                    observer.publish()
                last = now
                first_seen = bool(a.count)
            await asyncio.sleep(1 if ok else 60)
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    root = Path("/data")
    if not os.path.ismount(root):
        raise SystemExit("persistent mount /data required")
    path = root / "scalper-v1"
    first = not path.exists()
    if first:
        path.mkdir(mode=0o700)
    if os.getuid() == 0:
        if path.is_symlink():
            raise SystemExit("unexpected symlink")
        if first:
            os.chown(path, 10001, 10001)
        os.setgroups([])
        os.setgid(10001)
        os.setuid(10001)
    db = Ledger(path, init=first)
    try:
        with status_server(path):
            asyncio.run(run(db))
    finally:
        db.close()

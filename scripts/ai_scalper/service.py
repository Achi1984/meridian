"""One Linux worker per persistent directory. SQLite is the sole source of truth."""

import argparse
import asyncio
import fcntl
import json
import logging
import sqlite3
from contextlib import aclosing
from pathlib import Path

from engine import SYMS, Arena, InsufficientDepth, fill
from runner import batches, save


def encode(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":"))


class Ledger:
    def __init__(self, path, init=False):
        self.path = path
        self.sentinel = None
        self.maker = None
        if init:
            path.mkdir(exist_ok=True, parents=True)
        self.lock = (path / "worker.lock").open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            file = path / "ledger.sqlite"
            if init:
                file.touch(exist_ok=False)
            self.db = sqlite3.connect(file.resolve().as_uri() + "?mode=rw", uri=True)
            self.db.execute("pragma synchronous=FULL")
            if init:
                self.db.executescript("""
                create table state(id integer primary key check(id=1), doc text not null);
                create table ticks(ts integer primary key, batch text not null);
                create table trades(ts integer, bot text, doc text, primary key(ts,bot));
                create table gaps(ts integer primary key, missed integer);
                """)
                with self.db:
                    self.db.execute(
                        "insert into state values(1,?)",
                        (encode(self.snapshot(Arena())),),
                    )
            self.restore()
        except BaseException:
            self.close()
            raise

    def close(self):
        if hasattr(self, "db"):
            self.db.close()
        self.lock.close()

    @staticmethod
    def snapshot(arena):
        return {
            "version": 1,
            "ts": arena.ts,
            "count": arena.count,
            "window": len(arena.history["BTC"]),
            "bots": [{**vars(b), "model": vars(b.model)} for b in arena.bots],
        }

    def restore(self):
        a = Arena()
        data = json.loads(
            self.db.execute("select doc from state where id=1").fetchone()[0]
        )
        if data["version"] != 1 or not 0 <= data["window"] <= 301:
            raise ValueError("incompatible ledger")
        a.count, a.ts = data["count"], data["ts"]
        for b, row in zip(a.bots, data["bots"], strict=True):
            model = row.pop("model")
            if (
                row.keys() != vars(b).keys() - {"model"}
                or model.keys() != vars(b.model).keys()
                or row["id"] != b.id
            ):
                raise ValueError("bad account")
            vars(b).update(row)
            vars(b.model).update(model)
        rows = self.db.execute(
            "select ts,batch from ticks order by ts desc limit ?", (data["window"],)
        ).fetchall()
        if len(rows) != data["window"] or bool(rows) != (a.ts is not None):
            raise ValueError("missing tape")
        for offset, (ts, batch) in enumerate(rows):
            items = json.loads(batch)
            if (
                ts != a.ts - offset
                or len(items) != 3
                or {x["symbol"] for x in items} != set(SYMS)
            ):
                raise ValueError("broken tape")
            for e in items:
                if e["ts"] != ts:
                    raise ValueError("timestamp mismatch")
                a.history[e["symbol"]].appendleft(e)
        a.log = [
            json.loads(r[0])
            for r in self.db.execute(
                "select doc from trades order by ts desc,bot desc limit 20"
            )
        ][::-1]
        self.gaps = self.db.execute("select count(*) from gaps").fetchone()[0]
        self.arena = a

    def tick(self, group):
        a = self.arena
        ts = group[0]["ts"]
        missed = 0 if a.ts is None else ts - a.ts - 1
        if missed < 0:
            raise ValueError("duplicate or past event")
        n = len(a.log)
        try:
            if missed:
                for h in a.history.values():
                    h.clear()
                for b in a.bots:
                    b.pending = "Datenlücke" if b.pos else None
                a.ts = ts - 1
            a.tick(group)
            with self.db:
                self.db.execute("insert into ticks values(?,?)", (ts, encode(group)))
                if missed:
                    self.db.execute("insert into gaps values(?,?)", (ts, missed))
                for trade in a.log[n:]:
                    self.db.execute(
                        "insert into trades values(?,?,?)",
                        (ts, trade["bot"], encode(trade)),
                    )
                self.db.execute(
                    "update state set doc=? where id=1", (encode(self.snapshot(a)),)
                )
                if ts % 600 == 0:
                    self.db.execute("delete from ticks where ts<=?", (ts - 86400,))
            self.gaps += int(bool(missed))
            del a.log[:-20]
        except BaseException:
            self.restore()
            raise

    def gap_stats(self):
        end = self.arena.ts or 0
        cutoff = end - 86400
        last, total, longest = self.db.execute(
            "select max(ts),coalesce(sum(missed),0),coalesce(max(missed),0) from gaps"
        ).fetchone()
        count, recent = self.db.execute(
            "select count(*),coalesce(sum(min(missed,ts-?)),0) from gaps where ts>? and ts<=?",
            (cutoff, cutoff, end),
        ).fetchone()
        return dict(last=last, missed=total, max=longest, events24h=count, missed24h=recent)

    def sentinel_status(self):
        if self.sentinel is not None:
            try:
                row = self.sentinel.summary()
                if row["asof"] == self.arena.ts and len(encode(row)) < 10000:
                    return row
            except Exception as exc:
                logging.error("Sentinel snapshot failed: %s", type(exc).__name__)
                self.sentinel = None
        return None

    def maker_status(self):
        if self.maker is not None:
            try:
                row = self.maker.summary()
                if row["asof"] == self.arena.ts and len(encode(row)) < 4096:
                    return row
            except Exception as exc:
                logging.error("maker snapshot unavailable: %s", type(exc).__name__)
                self.maker = None
        return None

    def publish(self, error=None):
        data = self.arena.report("paper")
        data["gaps"] = self.gaps
        data["gapStats"] = self.gap_stats()
        if row := self.maker_status():
            if error:
                row["state"] = "Datenstopp"
            data["maker"] = row
        if row := self.sentinel_status():
            if error:
                row["state"] = "Datenstopp"
            data["sentinel"] = row
        data["window"] = len(self.arena.history["BTC"])
        for b in data["bots"]:
            b["valid"] = b["shadow"]["count"]
            # Bot.report() returns a copy. Mark only the exported copy, using
            # the same executable side, depth and slippage as open_pnl.
            if pos := b["position"]:
                book = self.arena.history[pos["symbol"]][-1]
                pos["mark"] = fill(book, -pos["d"], pos["qty"])[0]
            if error:
                b["state"] = "Datenstopp"
        if error:
            data["error"] = error
        try:
            save(self.path / "status.json", data)
        except OSError as exc:
            raise RuntimeError("status publication failed") from exc


async def serve(db, limit=0, observer=None):
    from websockets.exceptions import WebSocketException

    from feed import FeedError

    attempts = done = 0
    thin = False
    while True:
        try:
            async with aclosing(batches()) as stream:
                async for group in stream:
                    try:
                        previous = db.gaps
                        db.tick(group)
                    except InsufficientDepth:
                        # Ledger.tick restored the last complete second. Keep
                        # the stream, and use normal gap handling on recovery.
                        if not thin:
                            db.publish("depth")
                            logging.getLogger(__name__).warning("incomplete exit depth")
                        thin = True
                        continue
                    if db.maker is not None:
                        try:
                            db.maker.observe(group)
                        except Exception as exc:
                            logging.error("maker halted: %s", type(exc).__name__)
                            db.maker = None
                    if db.sentinel is not None:
                        try:
                            db.sentinel.observe(group)
                        except Exception as exc:
                            logging.error("Sentinel disabled: %s", type(exc).__name__)
                            db.sentinel = None
                    if observer is not None:
                        observer.observe(group)
                    done += 1
                    attempts = 0
                    if thin or previous != db.gaps or done % 5 == 1 or done == limit:
                        db.publish()
                    thin = False
                    if limit and done >= limit:
                        return
        except (FeedError, WebSocketException, OSError, TimeoutError) as exc:
            db.publish(type(exc).__name__)
            reason = str(exc) if isinstance(exc, FeedError) else type(exc).__name__
            logging.getLogger(__name__).warning("feed paused: %s", reason)
            attempts += 1
            await asyncio.sleep(min(60, 2 ** min(6, attempts)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--init", action="store_true", help="create a new ledger only")
    parser.add_argument("--seconds", type=int, default=0)
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("negative duration")
    db = Ledger(args.path, args.init)
    try:
        if not args.init:
            try:
                asyncio.run(serve(db, args.seconds))
            except BaseException as exc:
                db.publish(type(exc).__name__)
                raise
    finally:
        db.close()

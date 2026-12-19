import tempfile
import unittest
from pathlib import Path

from service import Ledger
from test_engine import batch


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.db = Ledger(self.path, True)
        self.addCleanup(lambda: self.db.close())

    def restart(self):
        self.db.close()
        self.db = Ledger(self.path)

    def test_locked_and_no_reinitialization(self):
        with self.assertRaises(BlockingIOError):
            Ledger(self.path)
        self.db.close()
        with self.assertRaises(FileExistsError):
            Ledger(self.path, True)
        self.db = Ledger(self.path)

    def test_gap_cancels_pending(self):
        self.db.tick(batch(1))
        self.db.arena.bots[0].pending = ("BTC", 1)
        self.db.tick(batch(5))
        self.restart()
        self.assertEqual(self.db.gaps, 1)
        self.assertIsNone(self.db.arena.bots[0].pos)
        self.assertEqual(len(self.db.arena.history["BTC"]), 1)

    def test_gap_exit_is_excluded(self):
        self.db.tick(batch(1))
        self.db.arena.bots[0].pending = ("BTC", 1)
        self.db.tick(batch(2))
        self.restart()
        self.db.tick(batch(4))
        self.restart()
        b = self.db.arena.bots[0]
        self.assertLess(b.equity, 1000)
        self.assertEqual((b.trades, b.model.n), (1, 0))
        self.assertEqual(self.db.arena.log[0]["reason"], "Datenlücke")
        with self.assertRaises(ValueError):
            self.db.tick(batch(4))
        self.assertEqual(
            self.db.db.execute("select count(*) from trades").fetchone()[0], 1
        )

    def test_funding_blocks_gap(self):
        self.db.tick(batch(1))
        self.db.arena.bots[0].pending = ("BTC", 1)
        self.db.tick(batch(2))
        later = batch(86401)
        for e in later:
            e["funding_ts"] = 172800
        with self.assertRaises(ValueError):
            self.db.tick(later)
        self.restart()
        self.assertEqual(self.db.arena.ts, 2)
        self.assertIsNotNone(self.db.arena.bots[0].pos)

    def test_damage_is_not_reset(self):
        self.db.tick(batch(1))
        self.db.db.execute("delete from ticks")
        self.db.db.commit()
        self.db.close()
        with self.assertRaises(ValueError):
            Ledger(self.path)

    def test_restart_after_model_training(self):
        self.db.tick(batch(1))
        self.db.arena.bots[0].pending = ("ETH", -1)
        for t in range(2, 303):
            self.db.tick(batch(t))
        before = self.db.snapshot(self.db.arena)
        self.restart()
        self.assertEqual(self.db.snapshot(self.db.arena), before)
        self.assertEqual(self.db.arena.bots[0].model.n, 1)

    def test_feed_reconnect(self):
        import asyncio
        from unittest.mock import patch

        from feed import FeedError
        from service import serve

        async def broken():
            yield batch(1)
            raise FeedError("gap")

        async def healthy():
            yield batch(5)

        with (
            patch("service.batches", side_effect=[broken(), healthy()]),
            patch("service.asyncio.sleep") as delay,
            self.assertLogs("service"),
        ):
            asyncio.run(serve(self.db, 2))
            delay.assert_awaited_once()
        self.restart()
        self.assertEqual(
            (self.db.gaps, self.db.arena.count, self.db.arena.ts), (1, 2, 5)
        )

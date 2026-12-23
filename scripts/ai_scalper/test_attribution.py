import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from attribution import audit
from engine import Bot
from test_engine import batch
from test_sentinel import market


class AttributionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger.sqlite"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE state(id INTEGER PRIMARY KEY,doc TEXT);
            CREATE TABLE ticks(ts INTEGER PRIMARY KEY,batch TEXT);
            CREATE TABLE trades(ts INTEGER,bot TEXT,doc TEXT);
        """)
        bot = Bot("S1")
        log = []
        for i, d in enumerate((1, -1)):
            ts = i*400 + 301
            for t in range(ts-300, ts):
                self.tick(batch(t))
            self.tick(market(ts, d))
            bot.pending = ("BTC", d)
            for offset, move in enumerate((.41, 1.4, 1.3), 1):
                group = market(ts+offset, d, move)
                self.tick(group)
                bot.step(ts+offset, {"BTC": group[0]}, [], log)
            self.db.execute("INSERT INTO trades VALUES (?,?,?)",
                            (ts+3, bot.id, json.dumps(log[-1])))
        state = dict(version=1, ts=704, bots=[dict(id="S1", cash=bot.cash, trades=2)])
        self.db.execute("INSERT INTO state VALUES(1,?)", (json.dumps(state),))
        self.db.commit()

    def tick(self, group):
        self.db.execute("INSERT INTO ticks VALUES (?,?)", (group[0]["ts"], json.dumps(group)))

    def test_read_only_and_side_costs(self):
        before = self.path.read_bytes()
        result = audit(self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(result["byBot"]["S1"]["combinedPass"]["kept"]["trades"], 2)
        first, second = result["rows"]
        self.assertEqual(second["cashBefore"], 1000 + first["net"])
        self.assertEqual(second["scoutDirection"], -1)
        self.assertEqual(first["score"], 100)
        self.assertAlmostEqual(first["exitFee"], first["exit"]*first["qty"]*.0005)
        self.assertGreater(first["exitSlippage"], 0)

    def test_missing_window_preserves_cash(self):
        self.db.execute("DELETE FROM ticks WHERE ts IN (1,304)")
        self.db.commit()
        result = audit(self.path)
        self.assertEqual(result["total"]["missingWindow"]["trades"], 1)
        self.assertEqual(result["total"]["vetoPass"]["removed"]["trades"], 0)
        first, second = result["rows"]
        self.assertIsNone(first["exitSpread"])
        self.assertIsNone(first["vetoPass"])
        self.assertEqual(second["cashBefore"], 1000 + first["net"])

    def test_separate_signal_and_fill_checks(self):
        self.db.execute("UPDATE ticks SET batch=? WHERE ts=301", (json.dumps(market(301, shift=.22)),))
        self.db.commit()
        row = audit(self.path)["rows"][0]
        self.assertEqual(row["signalVeto"], "Kosten")
        self.assertIsNone(row["fillVeto"])
        self.assertFalse(row["combinedPass"])

    def test_fill_veto_after_signal_passes(self):
        for ts in range(2, 301):
            self.db.execute("UPDATE ticks SET batch=? WHERE ts=?", (json.dumps(market(ts, shift=.4)), ts))
        self.db.commit()
        row = audit(self.path)["rows"][0]
        self.assertIsNone(row["signalVeto"])
        self.assertEqual(row["fillVeto"], "Kosten")
        self.assertFalse(row["vetoPass"])

    def test_reject_incomplete_history(self):
        self.db.execute("DELETE FROM trades WHERE ts=704")
        self.db.commit()
        with self.assertRaises(ValueError):
            audit(self.path)



    def test_worker_can_commit_during_each_assessment(self):
        from unittest.mock import patch
        from attribution import assess
        self.db.execute("PRAGMA busy_timeout=0")
        def concurrent(reader, trade, cash):
            with self.db:
                self.db.execute("INSERT INTO ticks VALUES (?,?)", (1000+trade["ts"], "[]"))
            return assess(reader, trade, cash)
        with patch("attribution.assess", concurrent):
            self.assertEqual(len(audit(self.path)["rows"]), 2)

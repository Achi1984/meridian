import unittest
from archive import connect, ingest, as_of
from research import capture, parse


class Events(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.row = dict(id="coin", symbol="ABC", date="2027-01-01", amount=5, pctCirc=.05)
        self.snap = dict(updated="2026-12-21T00:00:00Z", events=[self.row])
        self.now = 1797872400

    def test_revision(self):
        for i, size in enumerate([5, 5, 7, 5]):
            self.row["amount"] = size
            capture(self.db, "calendar", self.snap, self.now+i)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 3)
        self.assertFalse(list(as_of(self.db, self.now-1)))
        row, = as_of(self.db, self.now+2)
        self.assertEqual((row["amount"], row["first_seen"], row["pct_of_circulating"]),
                         (7, self.now, 5))

    def test_removed(self):
        capture(self.db, "calendar", self.snap, self.now)
        self.row["date"] = "2027-01-02"
        capture(self.db, "calendar", self.snap, self.now+1)
        self.assertEqual([x["kind"] for x in as_of(self.db, self.now+1)],
                         ["no_longer_listed", "scheduled_unlock"])

    def test_bad_input(self):
        for ts in [self.now-86400, self.now+172800]:
            with self.assertRaises(ValueError):
                capture(self.db, "calendar", self.snap, ts)
        for records in [[], [("a", {}), ("a", {"x":1})]]:
            with self.assertRaises(ValueError):
                ingest(self.db, "test", 10, records)
        self.assertFalse(list(as_of(self.db, 20)))

    def test_change(self):
        r = dict(self.row, **{"from":100, "to":110})
        _, row = next(parse("changes", [r], self.now))
        self.assertEqual(row["pct_change"], 10)
        self.assertEqual(row["kind"], "reported_supply_change")

    def test_notice(self):
        r = dict(url="https://www.okx.com/help/test", title="Migration",
                 annType="announcements-delistings", pTime="1000")
        _, row = next(parse("okx", dict(code="0", data=[dict(details=[r])]), self.now))
        self.assertEqual(row["kind"], "notice")

    def test_partial_outage_and_restore(self):
        import json
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from research import run, URLS, TOKEN
        with TemporaryDirectory() as tmp, patch("builtins.print"):
            out = Path(tmp)
            data = {URLS["calendar"]: self.snap, TOKEN+"tokens.json":
                    dict(updated=self.snap["updated"], tokens=[dict(id="coin", circulating=100)])}
            with patch("research.time.time", return_value=self.now):
                run(out, data.__getitem__)
            data = {URLS["changes"]: [dict(self.row, **{"from": 10, "to": 12})]}
            with patch("research.time.time", return_value=self.now+5):
                run(out, data.__getitem__)
            rows = {r["feed"]:r for r in map(json.loads, (out/"events.jsonl").read_text().splitlines())}
            self.assertTrue(rows["calendar"]["feed_failed"])
            self.assertFalse(rows["changes"]["feed_failed"])
            self.assertEqual(rows["calendar"]["first_seen"], self.now)
            with self.assertRaises(RuntimeError):
                run(out, {}.__getitem__)

    def test_binance_catalog(self):
        article = dict(code="a123", title="Listing", releaseDate=1000)
        cat = dict(catalogId=48, catalogName="New", articles=[article])
        data = dict(code="000000", data=dict(catalogs=[cat]))
        self.assertEqual(next(parse("binance_new", data, self.now))[0], "a123")
        with self.assertRaises(ValueError):
            list(parse("binance_delist", data, self.now))

    def test_wrong_unit_and_same_second(self):
        with self.assertRaises(ValueError):
            capture(self.db, "calendar", self.snap, self.now, {"coin":10000})
        capture(self.db, "calendar", self.snap, self.now, {"coin":100})
        self.row["amount"] = 10
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            capture(self.db, "calendar", self.snap, self.now)
        row, = as_of(self.db, self.now)
        self.assertEqual(row["amount"], 5)

import gzip
import json
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path

from service import Ledger
from status_api import InternalHTTPServer, status_server
from test_engine import batch


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db = Ledger(self.path, init=True)
        self.addCleanup(self.db.close)
        self.port = self.enterContext(status_server(self.path, "127.0.0.1", 0))

    def get(self, path="/status.json", method="GET", coding="identity"):
        client = HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            client.request(method, path, headers={"Accept-Encoding": coding})
            response = client.getresponse()
            raw = response.read()
            if response.getheader("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return response.status, raw
        finally:
            client.close()

    def test_private_only(self):
        with InternalHTTPServer(("127.0.0.1", 0), None) as server:
            self.assertTrue(server.verify_request(None, ("10.0.4.1", 12345)))
            self.assertFalse(server.verify_request(None, ("8.8.8.8", 12345)))

    def test_only_status(self):
        self.assertEqual(self.get()[0], 503)
        self.db.tick(batch(1))
        self.db.publish()
        for path in (
            "/",
            "/ledger.sqlite",
            "/../ledger.sqlite",
            "/status.tmp",
            "/status.json?file=x",
        ):
            self.assertEqual(self.get(path)[0], 404)
        self.assertEqual(self.get(method="POST")[0], 501)
        status = self.path / "status.json"
        code, content = self.get()
        self.assertEqual(code, 200)
        report = json.loads(content)
        self.assertNotIn("recent", report)
        self.assertNotIn("shadow", report["bots"][0])
        self.assertEqual(report["asof"], 1)
        self.assertEqual(self.get(coding="gzip, deflate"), (200, content))
        status.unlink()
        status.symlink_to(self.path / "ledger.sqlite")
        self.assertEqual(self.get()[0], 503)

    def test_marks_equity_and_no_ledger_mutation(self):
        self.db.tick(batch(1))
        self.db.arena.bots[0].pending = ("BTC", 1)
        self.db.arena.bots[1].pending = ("BTC", -1)
        self.db.tick(batch(2))
        data = batch(3)
        for book in ("asks", "bids"):
            data[0][book][0][1] = 1
        self.db.tick(data)
        before = json.dumps(self.db.snapshot(self.db.arena))
        self.db.publish()
        report = json.loads(self.get()[1])
        self.assertEqual(report["window"], 3)
        self.assertEqual(before, json.dumps(self.db.snapshot(self.db.arena)))
        for b, direction in zip(report["bots"][:2], (1, -1), strict=True):
            p = b["position"]
            self.assertNotIn("forecast", p)
            self.assertNotIn("x", p)
            qty = p["qty"]
            self.assertGreater(qty, 1)
            entry = (100 + direction * 0.005) * (1 + direction * 0.0002)
            vwap = 100 - direction * (0.005 + 0.01 * (qty - 1) / qty)
            mark = vwap * (1 - direction * 0.0002)
            net = qty * (direction * (mark - entry) - (entry + mark) * 0.0005)
            self.assertAlmostEqual(p["mark"], mark)
            self.assertAlmostEqual(b["open_pnl"], net)
            self.assertAlmostEqual(b["equity"], 1000 + b["realized"] + net)
        self.assertIsNone(report["bots"][2]["position"])
        self.db.publish("FeedError")
        self.assertEqual(json.loads(self.get()[1])["bots"][0]["state"], "Datenstopp")

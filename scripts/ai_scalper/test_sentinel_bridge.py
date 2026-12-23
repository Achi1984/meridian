import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from sentinel import Sentinel
from service import Ledger, serve
from status_api import project
from test_engine import batch


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db = Ledger(self.path, init=True)
        self.addCleanup(lambda: self.db.close())
        self.db.sentinel = Sentinel()

    def play(self):
        async def groups():
            for n in (1, 2, 5, 6):
                yield batch(n)
        with patch("service.batches", groups), patch.object(
            self.db, "publish", wraps=self.db.publish
        ) as publish:
            asyncio.run(serve(self.db, 4))
            self.assertEqual(publish.call_count, 3)
        return json.loads((self.path / "status.json").read_bytes())

    def test_api(self):
        raw = self.play()
        s = raw["sentinel"]
        self.assertEqual((s["window"], s["gaps"], s["asof"]), (2, 1, 6))
        s["shadow"]["internal"] = 1
        s["recent"] = [dict(ts=1,symbol="BTC",side="long",score=55,
                            decision="Veto",reason="Spread",internal=1)] * 8
        data = json.loads(project(json.dumps(raw)))
        self.assertEqual(len(data["sentinel"]["recent"]), 5)
        self.assertNotIn("internal", str(data))
        self.db.publish("depth")
        data = json.loads(project((self.path / "status.json").read_bytes()))
        self.assertEqual(data["sentinel"]["state"], "Datenstopp")
        s["shadow"] = None
        self.assertNotIn("sentinel", json.loads(project(json.dumps(raw))))

    def test_clipped_gap(self):
        self.play()
        self.db.close()
        self.db = Ledger(self.path)
        self.assertEqual(self.db.gap_stats(), dict(last=5, missed=2, max=2, events24h=1, missed24h=2))
        self.db.arena.ts = 86404
        self.assertEqual(self.db.gap_stats()["missed24h"], 1)
        self.db.arena.ts += 1
        self.assertEqual(self.db.gap_stats()["events24h"], 0)

    def test_isolation(self):
        self.db.sentinel = Mock()
        self.db.sentinel.observe.side_effect = ValueError()
        with self.assertLogs(level="ERROR"):
            raw = self.play()
        self.assertNotIn("sentinel", raw)
        self.assertEqual(raw["asof"], 6)

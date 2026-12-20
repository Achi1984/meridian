import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from maker_depth import PairedMaker
from maker_volume import VolumeMaker, volume_gate, follow
from test_maker import batch, market, trade


def vol(g,n):
    g[0]["buy"] = n
    g[0]["sell"] = n
    return g


def setup(low=False):
    a,b = VolumeMaker(),PairedMaker()
    groups = [vol(batch(t),1 if not low else (10 if t <= 240 else 0)) for t in range(1,301)]
    groups += [market(301,volume=500 if low else 100),market(302,volume=500 if low else 100)]
    for g in groups:
        a.observe(g)
        b.observe(g)
    return a,b


class VolumeTest(unittest.TestCase):
    def assert_baselines_equal(self,a,b):
        x,y = a.summary(),b.summary()
        for k in ("net","trades","orders","filled","partial","fees"):
            self.assertEqual(x[k],y[k])
        for k in ("realized","trades","filled","partialExits","fees"):
            self.assertEqual(x["depth"][k],y["depth"][k])

    def test_gate_thresholds_and_gap(self):
        rows = [vol(batch(t),10)[0] for t in range(1,301)]
        self.assertIsNone(volume_gate(rows,100)[0])
        self.assertEqual(volume_gate(rows,10000000)[0],"low_volume_10")
        for e in rows[-60:]:
            e["buy"]=e["sell"]=1
        self.assertEqual(volume_gate(rows)[0],"low_volume_60")
        self.assertEqual(volume_gate(rows[:-1])[0],"volume_data")
        rows[-1]["ts"] += 1
        self.assertEqual(volume_gate(rows)[0],"volume_data")

    def test_high_volume_equal_to_depth_and_exit(self):
        a,b = setup()
        self.assertIsNotNone(a.volume.order)
        for g in [trade(a,qty=2),market(304,shift=1.4),market(305,shift=1.3)]:
            a.observe(g)
            b.observe(g)
        self.assert_baselines_equal(a,b)
        self.assertEqual(a.volume.cash,a.depth_test.cash)
        self.assertEqual(a.volume.trades,1)

    def test_low_volume_block_comparison(self):
        a,b=setup(True)
        self.assertIsNotNone(a.order)
        self.assertIsNone(a.volume.order)
        self.assertEqual(a.volume.blocked_orders,1)
        for g in [trade(a,qty=2),market(304,shift=1.4),market(305,shift=1.3)]:
            a.observe(g)
            b.observe(g)
        self.assert_baselines_equal(a,b)
        self.assertEqual(a.volume.filled,0)
        self.assertEqual(a.volume.blocked_fills,1)
        self.assertEqual(a.volume.blocked_closed,1)
        self.assertEqual(a.volume.blocked_depth_closed,1)
        self.assertAlmostEqual(a.volume.blocked_base_pnl,a.bot.cash-1000)
        self.assertAlmostEqual(a.volume.blocked_depth_pnl,a.depth_test.cash-1000)
        self.assertEqual(a.volume.cash,1000)

    def test_readonly_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.sqlite"
            with sqlite3.connect(p) as db:
                db.execute("CREATE TABLE ticks(ts integer primary key,batch text)")
                for i in range(1,5):
                    g=batch(i)
                    for e in g:
                        e.update(executionReady=True,sellLow=None,buyHigh=None,bookMs=i*1000)
                    db.execute("INSERT INTO ticks VALUES(?,?)",(i,json.dumps(g)))
            before=p.read_bytes()
            out=Path(d)/"status.json"
            follow(p,1,out,once=True)
            result=json.loads(out.read_text())
            self.assertEqual(result["volume"]["asof"],4)
            self.assertEqual(result["historicalThrough"],4)
            self.assertEqual(p.read_bytes(),before)


if __name__=="__main__":
    unittest.main()

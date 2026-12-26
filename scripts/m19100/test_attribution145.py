"""Accounting and event boundaries for M19.143."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from attribution145 import parts, explain
from history import M, LOCK
from portfolio120 import DAY

T = 1704067200000


def series(t):
    return [dict(time=t+k*M,open=1.) for k in range(482)]


class Attribution(unittest.TestCase):
    def test_fee_and_price(self):
        bars = series(T)
        bars[61]['open'] = 1.10
        bars[241]['open'] = 1.20
        base,r = parts(T,bars,{},61,241,100,14)
        self.assertAlmostEqual(base,20-.308)
        self.assertAlmostEqual(r['price'],-10)
        self.assertAlmostEqual(r['fees'],.014)
        self.assertAlmostEqual(r['delta'],-9.986)

    def test_funding_through_exit(self):
        rates = {T+480*M:.01}
        bars = series(T)
        self.assertAlmostEqual(parts(T,bars,rates,61,480,100,7)[1]['funding'],1.)
        self.assertEqual(parts(T,bars,rates,480,481,100,7)[1]['funding'],0.)
        rates[T+480*M] = -.01
        self.assertAlmostEqual(parts(T,bars,rates,61,480,100,7)[1]['funding'],-1.)

    def test_lock(self):
        with self.assertRaises(ValueError):
            parts(LOCK-241*M,[],{},61,241,100,7)

    def test_baseline_and_mismatch(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            (root/'m194').mkdir()
            (root/'m194/ALGO_bars.json').write_text('{"rates":{}}')
            (root/'m195/paths').mkdir(parents=True)
            (root/f'm195/paths/{T}.json').write_text(json.dumps(series(T)))
            entry = T+5*M
            left = [(entry,T+301*M,-.0014,-.0028,1.,False)]
            phase = {T//DAY*DAY:'bull'}
            changes = {(entry,'protect',7):(T+125*M,-.0014)}
            def run(mode):
                return explain(root,left,phase,changes,7,mode,'2024')
            self.assertEqual(run('recovery'),[])
            r, = run('adaptive')
            self.assertEqual((r['qty'],r['k'],r['extended'],r['delta']),(990,120,True,0.))
            changes[entry,'protect',7] = T+125*M,.05
            with self.assertRaises(ValueError):
                run('adaptive')

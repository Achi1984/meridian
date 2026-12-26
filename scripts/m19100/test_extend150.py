"""Synthetic extension, timing and accounting checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from extend150 import extend,horizon
from history import LOCK,M

T = 1704067200000


class Extension(unittest.TestCase):
    def setUp(self):
        self.flags = {T+k*M:(True,False,True) for k in (240,300,360,420)}

    def test_hard_max_and_first_failure(self):
        self.assertEqual(horizon(T,self.flags),480)
        for k in (240,300,360,420):
            for value in ((False,True,True),(True,True,False),(None,False,True)):
                self.assertEqual(horizon(T,{**self.flags,T+k*M:value}),k)
        self.assertEqual(horizon(T,{}),240)

    def test_no_future_reads(self):
        class Flags(dict):
            def get(self,t,default):
                if t>T+240*M:
                    raise AssertionError('late flag')
                return False,True,True
        self.assertEqual(horizon(T,Flags()),240)

    def test_year(self):
        with self.assertRaises(ValueError):
            horizon(LOCK-240*M,{})

    def test_scope_and_cadence(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for d in ('m194','m195/paths','m198out'):
                (root/d).mkdir(parents=True)
            (root/'m198out/signals.csv').write_text(f'signal\n{T}\n{T+480*M}\n')
            (root/'m194/ALGO_bars.json').write_text(json.dumps({'rates':{T+480*M:.01}}))
            bars = [dict(time=T+k*M,open=100.,volume=1) for k in range(721)]
            bars[485]['volume'] = 0
            bars[486]['open'] = 110.
            (root/f'm195/paths/{T}.json').write_text(json.dumps(bars))
            entry = T+5*M
            left = [(entry,T+241*M,-.0014,-.0028,100.,True),
                    (entry+480*M,T+721*M,-.0014,-.0028,100.,False)]
            changes = {(entry,'half',7):(T+121*M,0.),(entry+480*M,'half',14):(T+601*M,0.)}
            a,b = extend(root,left,changes,self.flags)
            self.assertEqual(b,left[1])
            self.assertEqual(left[0][1],T+241*M)
            self.assertEqual(a[:2],(entry,T+486*M))
            self.assertEqual(a[4:],(100.,True))
            self.assertAlmostEqual(a[2],.09-2.1*.0007)
            self.assertAlmostEqual(a[3],.09-2.1*.0014)

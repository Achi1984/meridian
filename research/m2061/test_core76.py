import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import core76 as c


class Core76(unittest.TestCase):
    def setUp(self):
        dates=c.calendar('early')
        self.marks={d:{'algo':500., '183':500.} for d in dates}
        self.boundaries=[datetime.combine(d,datetime.min.time(),timezone.utc) for d in dates+[dates[-1]+c.core56.DAY]]
        self.re=dict.fromkeys(self.boundaries,1000.)
        self.fx=dict.fromkeys(self.boundaries,1.)

    def test_wrong_journal(self):
        with TemporaryDirectory() as path:
            p=Path(path)/'data'
            p.write_text('other model')
            with self.assertRaises(ValueError):
                c.read_cash(p)

    def test_utc_gap(self):
        self.re.pop(self.boundaries[6])
        with self.assertRaises(ValueError):
            c.synchronized('early',7,self.marks,self.re,self.fx)

    def test_fx_opening(self):
        self.fx.pop(self.boundaries[0])
        with self.assertRaises(ValueError):
            c.synchronized('early',14,self.marks,self.re,self.fx)

    def test_no_missing_leg(self):
        self.marks[min(self.marks)].pop('183')
        with self.assertRaises(ValueError):
            c.crypto('early',self.marks)

    def test_no_extra_day(self):
        self.marks[max(self.marks)+c.core56.DAY]={}
        with self.assertRaises(ValueError):
            c.crypto('early',self.marks)

    def test_core_and_controls(self):
        self.marks[max(self.marks)]['183']=550.
        self.re[self.boundaries[-1]]=1050.
        self.fx[self.boundaries[-1]]=1.01
        stats=c.synchronized('early',7,self.marks,self.re,self.fx)
        self.assertEqual(len(stats),6)
        for monthly in (True,False):
            for name,r in [('RE134_60',.6*.0605+.2*.1),('pair',.05),('RE134',.0605)]:
                self.assertAlmostEqual(stats[name,monthly]['net'],1000*(1+r)*.9993/1.0007-1000)

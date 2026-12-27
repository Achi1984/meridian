import csv,unittest
from datetime import timedelta
from pathlib import Path
import replay as r
from claude114 import exit_index
from copilot118 import weight


class ExitTest(unittest.TestCase):
    def test_fill_after_signal(self):
        for path,idx in [([0,.01,.005,-.05,.05],3),([.01,.003],1),
                         ([.009,.004,-.05,.1],3),([.01,.006,.007,.08],3)]:
            self.assertEqual(r.exit_index(path),idx)
            self.assertEqual(exit_index(path),idx)

    def test_bad_path(self):
        for x in [[],[float('inf')],[float('nan')]]:
            with self.assertRaises(ValueError):
                r.exit_index(x)

    def test_prior_only(self):
        t=1643414400000
        today=r.day(t)
        prices={today-timedelta(days=i):100 for i in range(201)}
        prices[today]=1
        self.assertEqual(r.weight(r.btc_window(prices,t)),1)
        prices[today-timedelta(days=1)]=99
        w=r.btc_window(prices,t)
        self.assertEqual(weight(w),r.weight(w))
        self.assertEqual(r.weight(w),.5)
        del prices[today-timedelta(days=2)]
        with self.assertRaises(KeyError):
            r.btc_window(prices,t)

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            r.btc_window({},1796083200000)

    def test_ledger(self):
        t=1643414400000
        q=900000
        case=('early',14,[[t,t+3*q,.1,.09,1]],[[t,t+4*q,.04,.03,'ADA']],{})
        earlier={(t,'ADA'):(t+2*q,-.01)}
        def simulate(mode,allowed=True):
            return r.book(case,mode,{t:.5},{(t,'ADA'):allowed},earlier)
        self.assertEqual(simulate('fixed'),r.engine.simulate(*case,'fixed')[0])
        self.assertEqual(simulate('gate_limit'),r.engine.simulate(*case,'limit')[0])
        self.assertEqual(len(simulate('defensive_exit',False)),2)
        self.assertEqual(simulate('defensive_exit')[0]['exit'],t+2*q)
        self.assertLess(sum(x['size'] for x in simulate('defensive')),500)

    def test_completeness(self):
        with Path(__file__).with_name('scenarios.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),40)
        for x in rows:
            self.assertEqual(x['pass_case']=='True',float(x['dd15_pct'])<15 and
                all(float(x[k])>0 for k in ('net','without5weeks','delta')))
        with Path(__file__).with_name('impact.csv').open() as f:
            for x in csv.DictReader(f):
                self.assertEqual(int(x['earlier']),int(x['improved'])+int(x['worse']))
                self.assertAlmostEqual(float(x['total_delta']),float(x['same_size_delta'])+float(x['resizing_delta']),5)

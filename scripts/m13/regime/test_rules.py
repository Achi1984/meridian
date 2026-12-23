import unittest,csv
import numpy as np
from rules import triggers,schedule
from portfolio import simulate
from inputs import Signal
from datetime import date

class Rules(unittest.TestCase):
    def bars(self):
        a=np.tile([100.,103.,100.,100.,10.,0.],(33,1))
        a[15:30,4:]=[20,12]
        a[29,3]=103.
        return a

    def test_latency(self):
        a=self.bars()
        self.assertEqual(triggers(a,.1),(31,None))
        self.assertEqual(triggers(a[:31],.1),(None,None))
        a[29,5]=20
        a[15:29,5]=0
        self.assertIsNone(triggers(a,.1)[0])

    def test_volume_and_acceleration(self):
        a=self.bars()
        a[0,4]+=1
        self.assertIsNone(triggers(a,.1)[0])
        a=self.bars()
        a[24,3]=103
        self.assertIsNone(triggers(a,.1)[0])

    def test_stop_first(self):
        self.assertEqual(schedule(None,31,1.15,'stop',(31,31),True,True),(31,1.15,'stop',None))
        a=self.bars()
        a[0,3]=90
        self.assertEqual(triggers(a,.1)[1],2)

    def test_partial(self):
        prices=np.ones(7201)
        prices[2]=.88
        funding=np.zeros(7201)
        funding[2:]=.01
        funding[4:]=.03
        signal=Signal('X',date(2023,1,1),1e5,.1,prices,funding,{'vol':(4,1.1,'stop')})
        r,ts=simulate([signal],{},'vol',False,10,exits=lambda *args:(4,1.1,'stop',2))
        t=ts[0]
        self.assertAlmostEqual(t['funding'],.02*t['amount'])
        self.assertAlmostEqual(t['fees'],.00199*t['amount'])
        self.assertAlmostEqual(r['net'],(.01+.02-.00199)*t['amount'])

    def test_journal(self):
        with open('accounts.csv') as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),48)
        for r in rows:
            if r['bp']!='10' or r['block']!='full': continue
            with open('ledger_'+r['mode']+'.csv') as f: trades=list(csv.DictReader(f))
            self.assertEqual(len(trades),int(r['n']))
            self.assertAlmostEqual(sum(float(t['net']) for t in trades),float(r['net']),places=5)
            for t in trades:
                if t['partial']: self.assertLess(int(t['partial']),int(t['minutes']))
                self.assertAlmostEqual(float(t['amount'])*(1-float(t['exit_ratio']))+
                    float(t['funding'])-float(t['fees'])-float(t['penalty']),float(t['net']),places=5)

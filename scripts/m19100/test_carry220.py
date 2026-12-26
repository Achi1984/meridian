import unittest
from carry220 import DAY, STEP, WEEK, ERAS, replay, stats
from history import LOCK

M=ERAS[1][1]


class Carry(unittest.TestCase):
    def setUp(self):
        self.rates={t:.0001 for t in range(M,M+2*WEEK+1,32*STEP)}
        self.s={M+STEP+i*WEEK:100+i for i in range(3)}
        self.f={t:100 for t in self.rates}
        self.f.update({M+STEP+i*WEEK:102+i for i in range(3)})

    def simulate(self,positive=True,end=M+2*WEEK+DAY):
        return replay(self.s,self.f,self.rates,M,end,14,positive)

    def test_accounting(self):
        a,b=self.simulate()
        self.assertEqual(a['exit_ms'],b['entry_ms'])
        self.assertEqual(a['entry_ms'],M+STEP)
        self.assertEqual(a['settlements'],21)
        leg=500/1.0014
        self.assertAlmostEqual(a['funding'],leg/102*100*.0001*21)
        self.assertAlmostEqual(a['basis'],0)
        self.assertAlmostEqual(a['residual'],leg/100-leg/102)
        self.assertAlmostEqual(a['fees'],.0014*leg*(2+101/100+103/102))
        self.assertAlmostEqual(b['leg']*2*1.0014,1000+a['net'])

    def test_signal_and_boundary(self):
        self.rates[M]=0
        self.rates[M+WEEK]=-.01
        self.assertEqual(self.simulate(),[])
        a,b=self.simulate(False)
        self.assertAlmostEqual(a['funding'],a['leg']/102*100*(20*.0001-.01))
        self.assertAlmostEqual(b['funding'],b['leg']/103*100*21*.0001)
        self.rates[M]=.0001
        self.assertEqual(self.simulate(),[dict(a,last_rate=.0001)])

    def test_no_partial(self):
        self.assertEqual(len(self.simulate(end=M+WEEK)),0)
        self.assertEqual(len(self.simulate(end=M+2*WEEK)),1)

    def test_ex5(self):
        r=stats([dict(exit_ms=M+i*WEEK,net=i-1,spot_pnl=0,short_pnl=0,basis=0,
                      residual=0,funding=i,fees=1) for i in range(6)])
        self.assertEqual(r['ex5'],-1)
        self.assertAlmostEqual(r['realized_dd_pct'],.1)

    def test_lock(self):
        with self.assertRaisesRegex(ValueError,'locked'):
            self.simulate(end=LOCK)

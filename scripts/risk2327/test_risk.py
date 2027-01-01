import unittest
from datetime import date
from risk import load, dates, ratio, size, risk, prepare, RULES, account

class Checks(unittest.TestCase):
    def test_calendar(self):
        for d,_ in load():
            ts=dates(d)
            self.assertEqual(len(ts),31)
            self.assertEqual(date.fromisoformat(ts[-1]).weekday(),6)
            self.assertLess(ts[-1],d)

    def test_regime(self):
        self.assertEqual([ratio(1,t) for t in [-.06,-.05,0,.05,.06]],[1,.5,.5,.5,0])
        self.assertEqual([ratio(-1,t) for t in [-.06,-.05,0,.05,.06]],[0,.5,.5,.5,1])

    def test_budget_and_cap(self):
        legs=[['ETH',0,0],['A',1,.1],['B',1,.1]]
        for k in (.02,.00001):
            r=[[k*(-1)**i for i in range(30)],[k*(i%3-1) for i in range(30)],
               [k*2*(i%5-2) for i in range(30)]]
            p,t=size(legs,r,.1)
            self.assertEqual(t==10,k==.02)
            for x in p.values():
                self.assertAlmostEqual(risk(x,r),t)
                self.assertLessEqual(sum(map(abs,x)),1000.00001)
            self.assertEqual(p['phase'][0],0)
            self.assertGreater(p['vol'][1],p['vol'][2])

    def test_account(self):
        groups,audit=prepare()
        self.assertEqual(sum(bool(x['reason']) for x in audit),24)
        for (_,side),rows in groups.items():
            for d,legs,pos in rows:
                self.assertTrue(all(x[1]==(1 if side=='long' else -1) for x in legs[1:]))
                if len(legs)==2:
                    for x,y in zip(pos['base'],pos['vol']):
                        self.assertAlmostEqual(x,y)
            for rule in RULES:
                a,log=account(rows,rule,.001)
                b,_=account(rows,rule,.002)
                self.assertAlmostEqual(a['net']-b['net'],a['fees'])
                skip=sorted(log,key=lambda d:-log[d]['net'])[:5]
                trimmed,_=account(rows,rule,.001,skip)
                self.assertAlmostEqual(trimmed['net'],a['net']-sum(log[d]['net'] for d in skip))

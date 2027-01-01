import unittest
from datetime import date,timedelta
from wallet import weight,events,replay,COINS,CASES


def legs():
    for i in range(-30, 2):
        day = date(2026,1,1)+timedelta(days=i*4)
        for lev,bp in CASES:
            for j,s in enumerate(sorted(COINS)):
                yield dict(date=str(day),year=day.year,side=1 if i<=0 else -1,
                           lev=lev,bp=bp,group='lag' if j<3 else 'strong',
                           symbol=s,pnl=.2 if i<=0 else -.1,hit=0)


class Tests(unittest.TestCase):
    def test_wait(self):
        self.assertEqual(weight([1]*29),0)
        self.assertEqual(weight([1]*30),.01)
        self.assertEqual(weight([-1,1]*15),0)

    def test_interior(self):
        # Paired r=1,-.95 has optimum f=.05/(2*.95).
        self.assertAlmostEqual(weight([1,-.95]*15),.05/1.9/8)
        self.assertAlmostEqual(weight([2,-1]*15),.01)

    def test_invalid(self):
        for v in (float('nan'),float('inf'),-1.1):
            with self.assertRaises(ValueError):
                weight([v])

    def test_budget(self):
        s,t = replay(events(list(legs())[::-1]),'all',10,11)
        self.assertEqual(t[0]['n_prior'],30)
        self.assertEqual(t[0]['notional'],100)
        self.assertEqual(t[0]['margin'],10)
        self.assertAlmostEqual(s['long_pnl'],2)
        self.assertAlmostEqual(s['short_pnl'],-1.002)
        self.assertAlmostEqual(s['dd_pct'],.1)
        self.assertAlmostEqual(s['end_usdt'],s['matched_usdt'])
        self.assertAlmostEqual(s['end_usdt'],s['fixed_usdt'])

    def test_skipped_returns_remain(self):
        rows = list(legs())
        for row in rows:
            if row['year']==2025:
                row['pnl']=0
        s,t = replay(events(rows),'lag',3,11)
        self.assertEqual(t[0]['reason'],'no_edge')
        self.assertAlmostEqual(s['missed_usdt'],2)
        self.assertEqual(t[1]['weight'],.01)
        self.assertEqual(s['end_usdt'],999)

    def test_no_lookahead(self):
        rows = list(legs())
        for x in rows:
            if x['year']==2026:
                x.update(pnl=-1,hit=1)
        _,t = replay(events(rows),'strong',5,22)
        self.assertEqual(t[0]['weight'],.01)
        self.assertEqual(t[0]['equity'],990)

    def test_grid(self):
        rows=list(legs())
        for bad in (rows[:-1],rows+[rows[0]],rows[:-36]+[
                dict(x,date='2026-01-03') for x in rows[-36:]]):
            with self.assertRaises(ValueError):
                events(bad)

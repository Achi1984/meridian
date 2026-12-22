from datetime import date
import unittest
from study import events, costs, signals, pnl, roll


class OpeningTests(unittest.TestCase):
    def test_dst_weekend(self):
        fri,mon = date(2026,3,6),date(2026,3,9)
        a,b,c = list(events({fri:'16:00',mon:'16:00'},60))
        self.assertEqual(a[3]-a[2],48*3600)
        self.assertEqual(a[2:4],b[2:4])
        self.assertEqual(c[3],b[5])
        self.assertTrue(roll(mon))

    def test_early_close(self):
        self.assertFalse(list(events({date(2026,11,27):'13:00',date(2026,11,30):'16:00'},15)))

    def test_relative(self):
        self.assertEqual(list(signals(100,50)),[('BTC','abs',1),('BTC','rel',1),('ETH','rel',-1)])
        self.assertEqual(list(signals(35,40)),[])

    def test_costs(self):
        maker,taker=costs('NQ',25000)
        self.assertAlmostEqual(maker,.1)
        self.assertAlmostEqual(taker,.3)
        self.assertAlmostEqual(costs('ES',6000)[1],1.)

    def test_outliers(self):
        rows=[dict(side=(-1)**i,raw=x+2,maker=x+1.5,taker=x+1,stress=x)
              for i,x in enumerate([500]*3+[-1]*57)]
        self.assertGreater(pnl(rows)['all_stress'],0)
        self.assertFalse(pnl(rows)['eligible'])
        self.assertFalse(pnl([])['eligible'])

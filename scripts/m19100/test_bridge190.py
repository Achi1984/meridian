import unittest
from pathlib import Path
import bridge190 as b


class Bridge(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(b.MONTHS),35)
        self.assertEqual(b.MONTHS[-1],'2026-11')
        for bad in ('2026-12','2027-01','2023-12'):
            with self.assertRaises(ValueError):
                b.source(Path('/tmp'),'ADA',bad,False)

    def test_funding_grid(self):
        events = [(b.START+i*32*b.STEP+18,8,.0001) for i in range(3)]
        self.assertEqual(len(b.settlements(events,b.START+b.DAY)),3)
        for bad in (events[1:],events[:-1],events[::2],events+events[-1:]):
            with self.assertRaises(ValueError):
                b.settlements(bad,b.START+b.DAY)

    def test_last_trade(self):
        t = b.END-2*b.DAY
        prices = {t+b.STEP:100,t+b.DAY+b.STEP:95}
        rates = {t:1}
        for i in (1,2,3):
            u = t+i*32*b.STEP
            rates[u] = -.001
            prices[u] = 100
        x,y,a,c,s = b.trade('ETH',t,prices,rates)
        self.assertEqual((x,y,s),(t+b.STEP,t+b.DAY+b.STEP,'ETH'))
        self.assertAlmostEqual(a,(-5+.3-.1365)/100)
        self.assertAlmostEqual(c,(-5+.3-.273)/100)
        for bad in (b.START+27*b.DAY,t+b.DAY,t+1):
            with self.assertRaises(ValueError):
                b.trade('ETH',bad,{}, {})

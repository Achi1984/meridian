import unittest
from pf110 import TEST, END, Capital, History, replay, sources, simulate


class BudgetTests(unittest.TestCase):
    def test_overlap_and_no_splitting(self):
        rows = [(TEST, TEST+3, 'trend','BTC', .03),
                (TEST+1,TEST+4,'trend','BTC', .2),
                (TEST+2,TEST+3,'trend','ALGO', .15),
                (TEST+3,TEST+4,'trend','BTC', -.03),
                (TEST+4,TEST+6,'trend','BTC', .03)]
        result = replay(rows,3,False,True)
        self.assertEqual((result['collision'], result['entered'],result['max_slots']),(2,3,2))
        self.assertAlmostEqual(result['nav'],1000.7)
        self.assertEqual(replay(rows,1,False,False)['full'],3)

    def test_locked_qt_and_deterministic(self):
        rows = [(TEST,TEST+4,'trend','ETH',.02)]
        rows += [(TEST+1,TEST+5,'qt',c,.03) for c in ('SOL','ADA','ETH')]
        self.assertEqual(replay(rows,3,True,False)['collision'],1)
        self.assertEqual(replay(rows,3,True,False),replay(rows[::-1],3,True,False))
        with self.assertRaises(ValueError):
            replay(rows[:-1],3,True,False)

    def test_future_profit_is_not_a_weight(self):
        prefix = [(TEST-32*86400-i*100,TEST-32*86400-i*100+10,'trend',c,r)
                  for i in range(1,11) for c,r in [('A',.03),('B',.06)]]
        for x in (-1,3):
            rows = prefix+[(TEST-32*86400,TEST,'trend','A',x),
                         (TEST,TEST+6,'trend','A',x),(TEST,TEST+6,'trend','B',.03)]
            trace = []
            replay(rows,1,True,False,trace)
            self.assertAlmostEqual(trace[0][1][0][2],2/3)
            self.assertAlmostEqual(trace[0][1][1][2],1/3)

    def test_open_never_credited(self):
        rows = [(END-3,END+1,'trend','ETH',.4),(END-2,END,'algo','ALGO',.1)]
        x = replay(rows,1,False,False)
        self.assertEqual((x['open'],x['full'],x['nav']),(1,1,1000))

    def test_latched_stops(self):
        c = Capital()
        c.book(TEST,-20)
        c.book(TEST+1,30)
        self.assertTrue(c.halted(TEST+2))
        self.assertFalse(c.halted(TEST+86400))
        c.book(TEST+86400,-61)
        self.assertTrue(c.halted(TEST+2*86400))
        self.assertFalse(c.halted(TEST+7*86400))
        c.book(TEST+7*86400,-50)
        self.assertTrue(c.halted(TEST+14*86400))

    def test_pf01_parity(self):
        for bp,baseline in [(11,1033.1108),(22,1028.889)]:
            data = list(sources(bp))
            self.assertEqual(simulate(data)['fixed'][0],baseline)
            for slots in (1,3):
                x = replay(data,slots,False,False)
                self.assertEqual(x['signals'],422)
                self.assertEqual(x['entered']+x['collision']+x['full'],422)
                self.assertLessEqual(x['max_slots'],slots)
                self.assertTrue(0<=x['usage']<=100)

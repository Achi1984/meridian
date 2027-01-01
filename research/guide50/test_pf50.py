import unittest
from pf50 import simulate, schedule, TEST, WINDOWS, weight, nominal_weight, sources


class PortfolioTests(unittest.TestCase):
    def test_locked_and_same_time(self):
        ds = [(TEST, TEST+8, 'trend','BTC', .03),
              (TEST, TEST+5, 'trend','ETH', .09),
              (TEST, TEST+4, 'algo','ALGO', -.1),
              (TEST+8, TEST+11, 'trend','SOL', .3),
              (TEST+9, TEST+11, 'trend','SOL', .1)]
        rows = list(schedule(ds))
        self.assertAlmostEqual(rows[0][1], -.02)
        self.assertIsNone(rows[1][1])
        self.assertAlmostEqual(rows[2][1], .1)

    def test_incomplete(self):
        qt = (TEST, TEST+8, 'qt','BTC', .03)
        with self.assertRaises(ValueError):
            list(schedule([qt]))
        with self.assertRaises(ValueError):
            list(schedule([qt,qt]))

    def test_open_locks_to_end(self):
        c = WINDOWS[1][1]
        r = simulate([(c-200,c+1,'algo','ALGO',.5),
                      (c-100,c-1,'trend','BTC',.5)])
        self.assertEqual((r['open_at_cut'],r['busy'],r['events'],r['fixed'][0]),(1,1,0,1000))

    def test_no_future_weight(self):
        prior = [(TEST-4000000+i*10, TEST-3999999+i*10, 'trend','ETH',.01) for i in range(30)]
        for ret in (-1, 1):
            trace = []
            simulate(prior+[(TEST,TEST+1,'algo','ALGO',ret)],audit=trace)
            self.assertEqual(trace[-1][3:],(30,.03,.03))
        for series in ([0.]*30,[-.1]*30,[.1]*29):
            self.assertEqual(weight(series),0)
            self.assertEqual(nominal_weight(series),0)

    def test_references(self):
        for bp, expected in ((11,1008.8788),(22,1006.414)):
            data = list(sources(bp))
            self.assertEqual(len([r for r in data if r[2]=='algo']),62)
            self.assertEqual(simulate([r for r in data if r[2]=='qt'])['fixed'][0],expected)
            r = simulate(data)
            self.assertEqual((r['warm'], r['events'], r['busy'],r['open_at_cut']),(57,62,360,0))

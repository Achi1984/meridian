import unittest
from replay import inputs, prices, terminal, run, path, stress, MIN


class Historical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run()

    def test_calendar_and_exits(self):
        self.assertEqual(self.data['candles'],10515)
        self.assertEqual(self.data['zero_volume'],11)
        rows = self.data['trades']
        self.assertEqual(len(rows),39)
        self.assertEqual(sum(r['trigger'] for r in rows),20)
        self.assertTrue(all(r['exit_boundary']>r['start'] for r in rows))

    def test_time_and_gap(self):
        bars = prices()
        t = next(t for t in inputs() if t['ledger'] and t['ledger']['reason']=='time')
        self.assertEqual(terminal(t,bars),(t['end']-30*MIN,False))
        del bars['WLD',t['end']-30*MIN]
        with self.assertRaises(KeyError):
            terminal(t,bars)

    def test_simultaneous(self):
        d = path({0:({'ALGO-120':-10,'WLD':8},[]),1:({'ALGO-120':8,'WLD':-10},[]),
                  2:({},[3,-4])})
        self.assertEqual(d['worst_open'],2)
        self.assertEqual(d['close_dd'],2)
        self.assertEqual(d['net'],-1)
        self.assertEqual(d['both_losing_minutes'],0)

    def test_replaces_mark(self):
        a = path({0:({'ALGO-240':4},[]),1:({'WLD':-3},[-1])})
        self.assertEqual(a['close_dd'],8)
        self.assertEqual(a['net'],-1)

    def test_crosscheck(self):
        expected = {'original':(116.61546,73.16534,33.94548),
                    'ewma':(112.18930,61.02508,35.95617),
                    'limit':(63.08833,38.44754,14.39047),
                    'joint':(61.70098,33.56757,16.90199)}
        for k,values in expected.items():
            for field,value in zip(('net','close_dd','worst_open'),values):
                self.assertAlmostEqual(self.data['scenarios'][k][field],value,places=5)

    def test_stress(self):
        self.assertAlmostEqual(stress(1000)['10']['buffer'],885)
        self.assertAlmostEqual(stress(2100)['5']['loss'],115.50)
        for k in ('limit','joint'):
            self.assertAlmostEqual(self.data['scenarios'][k]['peak'],1000)

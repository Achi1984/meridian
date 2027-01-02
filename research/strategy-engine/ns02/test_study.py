import unittest
from study import *


class Tests(unittest.TestCase):
    def test_calendar(self):
        dates = list(calendar())
        self.assertEqual(len(dates),118)
        self.assertEqual(dates[0][2],date(2022,1,31))
        self.assertEqual(dates[-1][-1],date(2026,12,18))
        self.assertIn(('2024-03','turn',date(2024,2,29),date(2024,3,4)),dates)
        for t,c in zip(dates[::2],dates[1::2]):
            self.assertEqual(c[2]-t[2],14*DAY)
            self.assertEqual(c[3]-t[3],14*DAY)
            self.assertEqual(len(minutes(*t[2:])),5761)

    def test_cost(self):
        self.assertEqual(net(D(100),D(100),11),D('-2.2'))
        self.assertEqual(net(D(100),D(101),33),D('3.367'))

    def test_concentration(self):
        s = summary([D(20),D(-2),D(4),D(1),D(-4)])
        self.assertEqual(s['ex3'],-6)
        self.assertEqual(s['closed_dd'],4)

    def test_flat(self):
        prices = {i:D(100) for _,_,a,b in calendar() for i in [minutes(a,b)[0],minutes(a,b)[-1]]}
        rows = list(evaluate(prices))
        self.assertEqual(report(rows)['decision'],'reject')
        with self.assertRaises(ValueError):
            report(rows[:-1])
        with self.assertRaises(ValueError):
            validate(rows,rows+[rows[0]])
        with self.assertRaises(ValueError):
            validate(rows,[dict(rows[0],net=1)]+rows[1:])

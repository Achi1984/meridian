from datetime import date,timedelta
import unittest
import rotation161 as r


class Rotation(unittest.TestCase):
    def test_calendar(self):
        for y in r.YEARS:
            self.assertEqual(sum(r.eligible(date(y,1,1)+timedelta(days=i)) for i in range(366)),303)
        self.assertFalse(r.eligible(date(2024,2,29)))
        self.assertFalse(r.eligible(date(2026,12,1)))
        self.assertFalse(r.eligible(date(2027,2,1)))

    def test_plateau(self):
        self.assertEqual(r.describe([1,1,0,1]+[-1]*92),(1,15,30,-1))
        self.assertEqual(r.describe([-1]*96),(-1,15,0,-1))
        self.assertEqual(r.describe([1]*96),(1,15,1440,1))

    def test_missing(self):
        for seq in ([0]*95,[0]*95+[float('nan')]):
            with self.assertRaises(ValueError):
                r.describe(seq)

    def test_effect(self):
        a,b=[dict(net=1),dict(net=3)],[dict(net=-2)]
        self.assertEqual(r.effect(a,b),(0,-6))
        self.assertEqual(r.effect(b,a),(0,6))

    def test_common_support(self):
        a=[dict(net=1,k='a'),dict(net=100,k='b')]
        b=[dict(net=3,k='a')]
        x,y=r.matched([a,b],'k')
        self.assertEqual((x['covered'],x['equal_mean'],y['equal_mean']),(1,1,3))

    def test_quantile(self):
        self.assertAlmostEqual(r.quantile([0,5,10],.975),9.75)

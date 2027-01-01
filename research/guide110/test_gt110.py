import unittest
from gt110 import components, decode, groups, load_rows, metrics, WEEK


class TestGt110(unittest.TestCase):
    def test_components(self):
        for side in (-1,1):
            t = dict(entry=100,exit=102,stop=100-side*5,side=side,funding=-.2)
            result = components(t)
            for x, value in zip(result, (side*2,-.2,-.101,-.0606)):
                self.assertAlmostEqual(x*5.16,value)

    def test_states(self):
        r = dict(ts=WEEK, prior_close='100', entry_close='102', state=0)
        self.assertEqual(len(decode([r])[0]),2)
        for rows in ([r,r],[dict(r,state=1)],[dict(r,entry_close='NaN')],
                     [r, dict(r,ts=WEEK*2)]):
            with self.assertRaises(ValueError):
                decode(rows)

    def test_frozen_partitions(self):
        rows = load_rows()
        cases = list(groups(rows))
        self.assertEqual(len(cases),20)
        self.assertEqual(len({t['start'] for t in rows}),995)
        for group, n in [(cases[1:3],1990),(cases[3:15],1980),(cases[15:17],1990)]:
            keys = [(r['symbol'],r['start']) for _,g in group for r in g]
            self.assertEqual((len(keys),len(set(keys))), (n,n))
        self.assertEqual(sum(len(g) for _,g in cases[-3:]),2*len(rows))
        for _,g in cases:
            gross,funding,fee,slip,net,stress,_ = metrics(g)
            self.assertAlmostEqual(gross+funding+2*(fee+slip),stress)
            self.assertLess(stress,net)

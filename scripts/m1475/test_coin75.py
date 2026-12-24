import unittest
from coin75 import attribute


def row(i, base, veto, blocked=False, relative=False, **kw):
    return dict(dict(basket='old', coin='AAA', t=1735689600 + i*900,
                     base=base, veto=veto, blocked=blocked, relative=relative,
                     ratio=None, up=True), **kw)


class AttributionTest(unittest.TestCase):
    def test_components_and_signs(self):
        rows = [row(0,-12,None,True,True), row(1,7,None,True),
                row(2,1.5,None), row(3,None,3), row(4,4,3),
                row(5,0,0), row(6,None,None,True,True)]
        result = next(r for r in attribute(rows) if r['year']=='all')
        self.assertEqual([result[k] for k in ('direct','indirect','added','resized')],
                         [5,-1.5,3,-1])
        self.assertEqual(result['delta'],5.5)
        self.assertEqual(result['shared_n'],2)
        self.assertEqual(result['relative_n'],1)
        self.assertEqual(result['relative_net'],-12)
        self.assertEqual((result['base_n'],result['veto_n']),(5,3))

    def test_year_and_coin(self):
        rows = [row(-1,.0000004,None,True), row(0,.0000004,None,True),
                row(0,None,1,coin='BBB'), row(0,None,2,basket='new')]
        ledger = {(r['basket'],r['coin'],r['year']):r for r in attribute(rows)}
        self.assertEqual(len(ledger),7)
        self.assertEqual(ledger['old','AAA','all']['direct'],-.000001)
        self.assertEqual(ledger['old','AAA','2024']['signals'],1)
        self.assertEqual(ledger['old','AAA','2025']['signals'],1)

    def test_invalid(self):
        x = row(0,None,None)
        for rows in ([x,x],[row(1,0,1,True)],[row(1,None,float('nan'))],
                     [row(0,None,None,t=1796083200)]):
            with self.assertRaises(ValueError):
                attribute(rows)

import unittest
from report50 import report


def row(i, phase, pnl, basket='old'):
    return dict(basket=basket, week=f'2025-{i:02}', phase=phase, pause7=pnl,
                green7=0.1 if phase=='green' else 0, avoid7=1 if phase!='red' else 0)


class WeeklyReport(unittest.TestCase):
    def test_denominators_and_separate_accounts(self):
        rows = [row(1,'green',2),row(2,'green',0),row(3,'green',-5),
                row(4,'red',-2),row(5,'red',1),row(6,'neutral',-1)]
        g, n, r = report(rows)
        self.assertEqual((g['wins'],g['losses'],g['flat']), (1,1,1))
        self.assertEqual((g['precision'],g['recall']), (.333333,.5))
        self.assertEqual((r['precision'],r['recall']), (.5,.333333))
        self.assertEqual((n['precision'],n['recall']), (None,None))
        self.assertEqual((g['pause7'],g['green7'],g['avoid7']), (-3,.3,3))
        self.assertEqual((g['top5'],n['top5'],r['top5']), (2,1,2))

    def test_ties_and_disjoint_baskets(self):
        rows = [row(6,'red',1)] + [row(i,'green',1) for i in range(1,6)]
        rows.append(row(1,'red',-1,'new'))
        a, _, b, g, _, r = report(rows)
        self.assertEqual((a['precision'],a['recall']), (None,None))
        self.assertEqual((b['recall'],g['top5'],r['top5']), (1,5,0))
        self.assertEqual(report(rows),report(reversed(rows)))

    def test_input(self):
        x = row(1,'neutral',0)
        for group in ([x,x],[dict(x,phase='missing')],[dict(x,avoid7=float('nan'))]):
            with self.assertRaises(ValueError):
                report(group)

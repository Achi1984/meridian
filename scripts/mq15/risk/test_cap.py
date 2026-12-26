import unittest
from cap import CUTOFF, allocate, guard, replay


def toy(prices,signals=None,funding=None):
    if signals is None:
        signals={0:1}
    return {'X':prices}, {'X':funding or [0.]*len(prices)}, {'X':signals}


class Cap(unittest.TestCase):
    def test_locked(self):
        guard(CUTOFF-1)
        with self.assertRaises(ValueError):
            guard(CUTOFF)

    def test_prorata(self):
        wishes={(4,'X'):200.,(8,'X'):100.,(16,'Y'):200.}
        result=allocate(wishes,{'X':350.},'cap')
        self.assertEqual(result,{(4,'X'):100.,(8,'X'):50.,(16,'Y'):200.})
        self.assertEqual(allocate(wishes,{'X':500.},'cap')[(4,'X')],0.)

    def test_flat(self):
        row=replay(toy([1.]*33),['X'],0,33,1,'cap')
        self.assertEqual(row['peak_asset'],500.)
        self.assertEqual(row['n'],4)
        self.assertEqual(row['forced'],0)
        self.assertAlmostEqual(row['net'],-.7)
        self.assertAlmostEqual(row['dd_pct'],.07)
        self.assertAlmostEqual(row['ex_episode'],row['net'])

    def test_funding_boundary(self):
        data=toy([1.]*33,funding=[.09]+[0.]*3+[.01]+[0.]*27+[.02])
        row=replay(data,['X'],0,33,2,'cap')
        self.assertAlmostEqual(row['funding_paid'],500*.01+125*.02)
        self.assertAlmostEqual(row['net'],-8.9)

    def test_exit_first(self):
        row=replay(toy([1.]*10,{0:1,4:1}),['X'],0,10,1,'cap')
        self.assertEqual(row['n'],5)
        self.assertEqual(row['forced'],2)
        self.assertAlmostEqual(row['turnover'],1250.)

    def test_mark_to_market(self):
        row=replay(toy([1.,.8]+[1.1]*31),['X'],0,33,1,'cap')
        self.assertAlmostEqual(row['dd_pct'],10.063)
        self.assertAlmostEqual(row['ex_episode'],0.)
        self.assertAlmostEqual(row['net'],50-.0007*1050)


if __name__=='__main__':
    unittest.main()

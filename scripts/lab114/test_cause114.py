from unittest import TestCase
from cause114 import paired, decompose, FEE


class CauseTest(TestCase):
    def test_paired_funding_sides_and_costs(self):
        op=[100.]*10
        op[8]=90.
        panel={'A':(op,[100.]*10,[98.]*10,{4:.2,6:.01,8:.01,9:.3},set(),[106.]*10)}
        signals={4:[(-2.,'A',True),(-2.,'A',False)],7:[(-2.,'A',True)]}
        pairs,excluded=paired(panel,signals,4,10,4)
        self.assertEqual(excluded,1)
        self.assertEqual({x['group'] for x in pairs},{'Alle','Jahr 1','5–<10 %','Durchhandel'})
        all_signals=next(x for x in pairs if x['group']=='Alle')
        self.assertEqual(all_signals['n'],1)
        self.assertAlmostEqual(all_signals['net_long'],-10-1.9-190*FEE)
        self.assertAlmostEqual(all_signals['net_short'],10+1.9-190*FEE)
        panel['A'][4].add(8)
        self.assertEqual(paired(panel,signals,4,10,4),([],2))

    def test_cost_reconciliation(self):
        row=dict(coin='ETH',exit_i=200,gross=-3.,cost=1.,funding=-.5,net=-3.5)
        rows=decompose([row,row])
        self.assertEqual(len(rows),3)
        self.assertTrue(all(x['net']==-7. and x['n']==2 for x in rows))
        self.assertRaises(ValueError,decompose,[dict(row,net=-4.5)])

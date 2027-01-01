import unittest
from report import aligned,trade,nonoverlap,stats

class FlowTests(unittest.TestCase):
    def setUp(self):
        self.r=dict(change=.01,t=27000,px=[99,100,101,102,103,104],missing=None,
                    funding=[[0,8,-.01,100],[28800,8,.001,102],[57600,8,.01,100]])

    def test_cost_sign_and_mark(self):
        x,y=[trade(self.r,15,s) for s in (1,-1)]
        self.assertAlmostEqual(x['net'],10-2.01-1.02)
        self.assertAlmostEqual(y['stress'],-10-4.02+1.02)
        self.assertAlmostEqual(x['net']+y['net'],-4.02)

    def test_gaps(self):
        self.r['missing']=32
        self.assertIsNone(trade(self.r,60,1))
        self.assertIsNotNone(trade(self.r,15,1))
        self.r['funding'].pop(1)
        self.assertIsNone(trade(self.r,15,1))

    def test_nonoverlap(self):
        xs=list(nonoverlap([dict(t=100),dict(t=100+23*3600),dict(t=100+24*3600)],1440))
        self.assertEqual(len(xs),2)
        self.assertEqual(xs[-1]['t'],86500)

    def test_missing_not_liquidation(self):
        x=dict(oi=-1,book=-1,funding_sign=-1,liq=None)
        self.assertIn('all3',aligned(x,-1))
        self.assertNotIn('flush',aligned(x,-1))
        x['liq']=1
        self.assertIn('flush',aligned(x,-1))
        self.assertEqual(aligned(x,1),['base'])

    def test_peak_and_trim(self):
        rows=[dict(direction=1,net=x,stress=x-1) for x in [5,-4,-1,3,7,-2]]
        s=stats(rows)
        self.assertEqual(s['dd'],5)
        self.assertEqual(s['double_ex5'],-5)

    def test_feature_clock(self):
        from prepare import reduce
        r=self.r
        r.update(metrics=[['date','sum_open_interest'],[[['1970-01-01 07:25:00','100']],[['1970-01-01 07:40:00','101']]]],
                 bookDepth=None,liquidationSnapshot=None)
        self.assertEqual(reduce(r)['oi'],1)
        self.assertEqual(r['funding_sign'],1)

    def test_book_direction(self):
        from prepare import reduce
        r=self.r
        def depth(t,bid,ask):
            return [[t,'-1',bid],[t,'1',ask]]
        r.update(metrics=None,bookDepth=[[],[depth('1970-01-01 07:29:30',1,2),depth('1970-01-01 07:44:30',2,1)]],liquidationSnapshot=None)
        self.assertEqual(reduce(r)['book'],1)

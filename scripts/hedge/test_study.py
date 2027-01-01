import unittest
from study import account, trade


class TestModel(unittest.TestCase):
    def setUp(self):
        self.a,self.b = [[ [100.]*10,[100.]*10,[],[] ] for i in range(2)]
        self.r = dict(legs=[self.a,self.b],distance=.05,day='x',weak='ALT',hours=8)

    def simulate(self,mode='fixed'):
        return trade(self.r,1000,8,mode,.001)

    def test_roundtrip(self):
        self.assertAlmostEqual(self.simulate()['net'],-2)
        self.assertAlmostEqual(trade(self.r,1000,8,'fixed',.002)['net'],-4)

    def test_funding(self):
        self.a[2] = [(0,8,.01),(8,8,.01),(9,1,.05)]
        self.b[2] = [(8,8,.002)]
        self.assertAlmostEqual(self.simulate()['net'],2)

    def test_gap_stop(self):
        self.a[1][1]=115
        self.a[0][2]=130
        result=self.simulate('stop')
        self.assertEqual((result['h'],result['reason']),(2,'stop'))
        self.assertAlmostEqual(result['net'],-152.15)

    def test_warning(self):
        self.a[1][1]=106
        self.b[0][2]=None
        self.assertEqual(self.simulate('warn')['h'],3)
        self.b[1][1]=104
        self.assertEqual(self.simulate('warn')['reason'],'time')

    def test_liquidation_first(self):
        self.a[1][1]=320
        stats,log=account([self.r,self.r],8,'fixed',.001)
        self.assertEqual((stats['n'],stats['liquidation'],log[0]['h']),(1,1,1))
        self.assertAlmostEqual(log[0]['balance'],1000-900*(1.1+.0031+.021))

    def test_resize(self):
        _,log=account([self.r,self.r],8,'dynamic',.001)
        self.assertAlmostEqual(log[0]['size'],200)
        self.assertAlmostEqual(log[1]['size'],199.92)

    def test_omit(self):
        _,log=account([self.r,dict(self.r,day='y')],8,'fixed',.001,['x'])
        self.assertEqual([x['size'] for x in log],[900])

    def test_archive(self):
        self.r['hours']=3
        self.assertEqual(self.simulate()['reason'],'archive')
        self.assertEqual(self.simulate()['h'],3)

from route540 import route,share,pd
import unittest

class Routing(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(route(5,0,1,-2),-2)
        self.assertEqual(route(4.99,750,8,-2),6)
        self.assertEqual(route(4,1100,-9,4),-9)
        self.assertEqual(route(4,0,7,5),0)

    def test_share(self):
        self.assertEqual(share([(1.,0.)]*14+[(14.,14.)]),.5)
        for data in [[(0.,0.)]*15,[(1,2)]*15,[(2,1)]*14]:
            with self.assertRaises(ValueError):
                share(data)

    def test_invalid(self):
        for v in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):
                route(2,v,1,1)

    def test_reference(self):
        a=pd.read_csv('routes.csv')
        b=pd.read_csv('../qt481-500/partials.csv')
        d=a[a.symbol=='ALGO'].merge(b,on=['start','cost'],validate='one_to_one')
        self.assertEqual(len(d),534)
        self.assertLess((d.partial_x-d.partial_y).abs().max(),1e-6)

    def test_split(self):
        a=pd.read_csv('summary.csv')
        for _,g in a.groupby(['symbol','cost','year']):
            z=g.set_index('arm')
            self.assertAlmostEqual(z.at['all','adaptive'],z.at['both','adaptive']+z.at['other','adaptive'],5)
            self.assertAlmostEqual(z.at['high','adaptive'],z.at['high','direct'],6)

    def test_budget(self):
        d=pd.read_csv('trace.csv')
        self.assertTrue(d.peak_reserved.le(3).all())
        self.assertTrue(d.per_market.le(1000/12+1e-7).all())
        self.assertTrue(d[d.prior<30].weight.eq(0).all())

import unittest
from hedge import load,run,week,positions

class Check(unittest.TestCase):
    def test_reference(self):
        results=run()
        for row,expected in zip(results[::5],[(48,53.869734,3.12484672,-16.18865035,35.40156255,-31.80542518),
                                             (45,84.4612127,2.75159831,32.10370642,72.53121511,22.36808222)],strict=True):
            for key,val in zip(('n','net','dd','ex5','double','both'),expected):
                self.assertAlmostEqual(row[key],val)

    def test_size(self):
        for _,legs in load():
            for cash in (860,1000,1230):
                p=positions(cash,legs,1,False)
                self.assertAlmostEqual(sum(p),0)
                for h in (0,.5):
                    self.assertEqual(positions(cash,legs,h,False)[1:],p[1:])
                    q=positions(cash,legs,h,True)
                    self.assertAlmostEqual(sum(map(abs,p)),sum(map(abs,q)))
                    self.assertAlmostEqual(q[0],-h*sum(q[1:]))

    def test_funding_and_cost(self):
        legs=[['ETH',0,0,1,1,[1]*120,[]],['ALT',-1,.1,1,1,[1]*120,[(0,8,.1),(120,8,.003)]]]
        path,parts=week(600,legs,0,False,.001)
        self.assertAlmostEqual(parts['paid'],-.03)
        self.assertAlmostEqual(path[119],-.02)
        self.assertAlmostEqual(path[-1],.01)

    def test_margin_guard(self):
        with self.assertRaises(ValueError):
            week(600,[['ETH',0,0,1,1,[1]*120,[]],['ALT',-1,.1,1,1,[100]*120,[]]],0,False,.001)

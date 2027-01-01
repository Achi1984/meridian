import unittest
from study import weight, outcome, trend, liquid, risk, scale, data
from control import matched

class Study(unittest.TestCase):
    def test_weights(self):
        for state in (-1,0,1):
            self.assertEqual(weight(state,True),(1,1))
            self.assertEqual(weight(state,False),(0,.5) if state==-1 else (1,1))

    def test_unchanged(self):
        for t in data():
            if t['state']!=-1:
                for rule in ('hard','half','volume','wait'):
                    self.assertEqual(outcome(t,rule),t['base'])

    def test_impact(self):
        r = list(trend())
        self.assertEqual(len(r),20)
        self.assertEqual(r[1][4],1540)
        self.assertAlmostEqual(r[1][6]-r[0][6],r[6][6]-r[5][6])
        self.assertAlmostEqual(r[2][6],(r[1][6]+r[0][6])/2)
        self.assertEqual(r[16][4],95)

    def test_counts(self):
        groups = matched(data())
        self.assertEqual(sum(n for a,n in groups),347)
        self.assertEqual(sum(len(a) for a,n in groups),797)

    def test_clusters(self):
        r = list(liquid())
        self.assertEqual(len(r),15)
        self.assertEqual(r[0][3:5],[185,35])
        for i in range(0,15,3):
            self.assertEqual(r[i][3],r[i+1][3]+r[i+2][3])
            self.assertLess(r[i][7],r[i][6])
        self.assertEqual(sum(x[3] for x in r[:12:3]),r[12][3])

    def test_scale(self):
        self.assertEqual(scale(None,0),(1,1,1,1))
        self.assertEqual(scale(-1,1),(1,.5,.5,.25))
        self.assertEqual(scale(0,2),(1,1,.5,.5))

    def test_replay(self):
        r = list(risk())
        self.assertEqual(len(r),15)
        self.assertEqual([x[4] for x in r[:6]],[62,62,172,172,172,172])
        self.assertAlmostEqual(r[0][7],1035.751,places=3)
        self.assertAlmostEqual(r[13][7],r[10][7]-r[8][7])

import unittest
from study360 import *
from prepare360 import size
from study310 import first,events


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=load()
        cls.panels=panels()

    def test_exact_boundaries(self):
        self.assertEqual(flags(1,2,5,1,4),(False,False))
        self.assertEqual(flags(-1,4,5,1,2),(False,False))
        self.assertEqual(flags(-1,3,5,1,2.1),(True,True))

    def test_base(self):
        a,b=self.panels
        self.assertEqual([len(a),len(b)],[1990,1449])
        self.assertEqual([sum(t['fast'] for t in g) for g in (a,b)],[446,341])
        for r in gt(self.panels):
            if r[1]!='Schluss2025':
                self.assertEqual(r[4]+r[6],446 if r[2]==1990 else 341)

    def test_wld_control(self):
        ref=s.read(ROOT/'guide260/entries.csv')
        base=[r for r in ref if r['name']=='WLD']
        w=[r for r in self.rows if r['coin']=='WLD']
        self.assertEqual(len(w),len(base))
        for a,b in zip(w,base):
            for k in ('start','end','side','entry','exit','funding'):
                self.assertAlmostEqual(a[k],float(b[k]))
        self.assertAlmostEqual(fsum(diff(t) for t in w),17.748,places=3)

    def test_clock(self):
        with chdir(ROOT/'guide310'):
            alarms=events()['proxy']
        for t in self.rows:
            self.assertEqual(t['cut'],first(t,alarms) or 0)
            if t['cut']:
                self.assertTrue(t['start']<t['cut']<t['end'])
                self.assertGreater(t['early'],0)
            else:
                self.assertEqual(diff(t),0)

    def test_attribution(self):
        a=list(lf(self.rows))
        self.assertEqual(len(a),20)
        for group in (a[1:11],a[12:15],a[15:17]):
            for k in (2,3,5,6,7,8,9):
                self.assertAlmostEqual(fsum(r[k] for r in group),a[0][k])

    def test_size(self):
        self.assertEqual(size([1]*49),100)
        self.assertLess(size(([1,2]*25)[:49]),1)
        self.assertTrue(all(0<r['size']<=100 for r in self.rows))

    def test_cost(self):
        p=list(pf(self.rows))
        self.assertEqual(len(p),10)
        for r in p:
            self.assertGreater(r[5],r[6])
            self.assertGreater(r[6],r[7])
        self.assertAlmostEqual(p[0][6],next(lf(self.rows))[6])

    def test_prior_loss_year(self):
        base=next(fixed_check())
        self.assertEqual(base[1:3],[160,30])
        self.assertAlmostEqual(base[-1],-116.826,places=3)

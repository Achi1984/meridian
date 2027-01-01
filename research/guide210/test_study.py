import unittest
import study
from prepare import rho

class Transfer(unittest.TestCase):
    def setUp(self):
        self.rows=study.load()

    def test_population(self):
        self.assertEqual(len(set((r['coin'],r['year']) for r in self.rows)),44)
        self.assertEqual(sum(r['down'] for r in self.rows),499)
        self.assertTrue(all(r['keep'] for r in self.rows if not r['down']))

    def test_dates(self):
        self.assertTrue(all(r['end']>r['start'] and r['start']%14400==0 for r in self.rows))
        self.assertEqual(self.rows,sorted(self.rows,key=lambda r:(r['start'],r['coin'])))

    def test_summary(self):
        gt=list(study.gt(self.rows))
        self.assertEqual(len(gt),20)
        self.assertAlmostEqual(gt[0][6],gt[16][6]+gt[17][6])
        self.assertAlmostEqual(gt[0][6],gt[18][6])
        self.assertLess(gt[0][-1],0)

    def test_random(self):
        g=[dict(week=1,side=s,base=x,keep=k) for s,x,k in
           [(1,4,True),(1,6,False),(-1,-1,True)]]
        self.assertEqual(study.control(g),4)

    def test_costs(self):
        lf=list(study.lf())
        self.assertEqual(len(lf),15)
        self.assertEqual(lf[0][3],lf[3][3]+lf[6][3])
        for r in range(0,15,3):
            for h in (5,6):
                self.assertGreater(lf[r][h],lf[r+1][h])
                self.assertGreater(lf[r+1][h],lf[r+2][h])

    def test_correlation(self):
        a=list(range(180))
        self.assertIsNone(rho(a[:179],a[:179],1,1))
        self.assertIsNone(rho(a,[1]*180,1,1))
        self.assertAlmostEqual(rho(a,a,-1,1),-1)
        self.assertEqual(study.size('rho',[.6]),.5)
        self.assertEqual(study.size('rho',[None]),.5)
        self.assertEqual(study.size('rho',[-.7]),1)

    def test_portfolio(self):
        pf=list(study.pf(self.rows))
        self.assertEqual(len(pf),15)
        for i in range(5):
            self.assertAlmostEqual(pf[i][8],pf[i+5][8]+pf[i+10][8])
            self.assertLessEqual(pf[i][7],pf[i][3])
        self.assertEqual(pf[1][3],pf[3][3])

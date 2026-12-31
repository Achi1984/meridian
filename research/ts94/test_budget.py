import unittest
from budget import ROOT,D,EPS,CAP,PAPER,combine,simulate,summary,render,paper_at

class SharedBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=simulate()
        cls.results,cls.assets=summary(cls.rows)

    def test_synchronous(self):
        snap={'A':(1,{'open':('ALGO',100)}),'B':(1,{'reserved':('ALGO',15)})}
        self.assertEqual(combine(['A','B'],snap,1),{'ALGO':115})
        with self.assertRaises(ValueError):
            combine(['A','B','RE134'],snap,1)
        with self.assertRaises(ValueError):
            combine(['A','B'],snap,2)
        with self.assertRaises(ValueError):
            combine(['A','B','B'],snap,1)
        snap['B']=(1,{})
        self.assertEqual(combine(['A','B'],snap,1),{'ALGO':100})

    def test_invalid_or_duplicate_exposure(self):
        for leg in [{'b':('ALGO',-2)}, {'b':('WLD','NaN')},{'a':('WLD',1)}]:
            with self.assertRaises(ValueError):
                combine(['A','B'],{'A':(1,{'a':('ALGO',1)}),'B':(1,leg)},1)

    def test_release(self):
        lots=[dict(start=0,end=n,shared='40',request='100',lot='A',arm='ALGO-'+str(n)) for n in (120,240)]
        for t,expected in [(0,40),(119,40),(120,20),(239,20),(240,0)]:
            self.assertEqual(combine(PAPER,paper_at(lots,t,D('.5')),t).get('ALGO',0),expected)
        lots[0]['lot']='B'
        with self.assertRaises(ValueError):
            paper_at(lots,0,D('.5'))

    def test_cap(self):
        for r in self.rows:
            if r['mode']=='shared':
                self.assertLessEqual(r['gross'],CAP+EPS)
                self.assertLessEqual(r['paper'],CAP/2+EPS)
                self.assertLess(abs(r['gross']-r['paper']-CAP/2),EPS)
        self.assertTrue(any(r['paper']==0 for r in self.rows))

    def test_duration_and_shocks(self):
        self.assertEqual(len(self.results),8)
        for r in self.results:
            shared=r['mode']=='shared'
            full=r['window']=='closed'
            self.assertEqual(r['observed_h'],389 if full else 42)
            self.assertEqual(r['paper_h'],140 if full else 14)
            self.assertEqual(r['above_055_h'],0 if shared else r['observed_h'])
            self.assertEqual(r['above_105_h'],r['paper_h'] if shared else r['observed_h'])
            self.assertEqual(r['loss_055'],10 if shared else 65)
            self.assertEqual(r['same_asset_overlap_h'],0)

    def test_files(self):
        self.assertEqual(render(self.results),(ROOT/'results.csv').read_text())
        self.assertEqual(render(self.assets),(ROOT/'assets.csv').read_text())

if __name__=='__main__':
    unittest.main()

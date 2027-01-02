import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'guide810'))
import study810 as s
import cost3948 as c

class Cost(unittest.TestCase):
    rows=list(s.read())

    def test_matches_study810(self):
        for tag,g in s.groups(self.rows):
            for mode in (False,True):
                for m in (1,3):
                    mine=c.run(g,mode,m)
                    ref=s.replay(g,mode,m)
                    self.assertEqual([(t,k) for t,k,*_ in ref],list(mine),tag)
                    for f in ref:
                        self.assertAlmostEqual(f[4],mine[f[0],f[1]][1],9)
                        self.assertAlmostEqual(f[2],mine[f[0],f[1]][0],9)

    def test_published_columns(self):
        for i,(tag,g) in enumerate(s.groups(self.rows)):
            for mode in (False,True):
                self.assertAlmostEqual(c.total(c.run(g,mode,1)),s.stats(s.replay(g,mode))[3],7)
                self.assertAlmostEqual(c.total(c.run(g,mode,3)),s.stats(s.replay(g,mode,3))[3],7)

    def test_decomposition_sums(self):
        for row in c.table(self.rows):
            self.assertAlmostEqual(row[7],row[8]+row[9]+row[10],7)
            self.assertEqual(row[11]+row[13],row[3])
            self.assertEqual(row[11]+row[12],row[4])

    def test_basis_unaffected(self):
        for row in c.table(self.rows):
            if row[2]=='Basis':
                self.assertEqual(row[7:11],[0.,0.,0.,0.])

    def test_toy(self):
        a={(1,'A'):(10,1.,.1),(2,'B'):(10,2.,.1)}
        b={(1,'A'):(5,.5,.05),(3,'A'):(10,1.,.1)}
        d=c.decompose(a,b)
        self.assertAlmostEqual(d[0],(.5-.1)-(1-.2))
        self.assertAlmostEqual(d[1],.8)
        self.assertAlmostEqual(d[2],-1.8)
        self.assertAlmostEqual(c.total(b)-c.total(a),sum(d[:3]))

if __name__=='__main__':
    unittest.main()

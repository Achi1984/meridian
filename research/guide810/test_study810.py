import unittest
import check_local,ref,short_ref
from study810 import *

class Study(unittest.TestCase):
    rows=list(read())

    def test_claude(self):
        for tag,g in groups(self.rows):
            self.assertEqual(ref.replay(g),[f[:3] for f in replay(g,True)],tag)
            alt=[dict(r,cost=3*r['cost']) for r in g]
            self.assertEqual(ref.replay(alt),[f[:3] for f in replay(g,True,3)],tag)

    def test_independent(self):
        for tag,g in groups(self.rows):
            n,net,h=check_local.verify(tag.split('+'))
            fills=replay(g,True)
            self.assertEqual((len(fills),digest(fills)),(n,h))
            self.assertAlmostEqual(stats(fills)[1],net)

    def test_copilot(self):
        count=0
        for v in ('BN','OKX'):
            for r in shorts(self.rows,v):
                for m in (1,2,3):
                    self.assertAlmostEqual(short_ref.net(r['entry'],r['exit'],r['size'],r['funding'],m),r['gross']-m*r['cost'])
                    count+=1
        self.assertEqual(count,1032)

    def test_partitions(self):
        for v in ('BN','OKX'):
            s=shorts(self.rows,v)
            self.assertTrue(all(r['start']<1767225600 for r in s))
            self.assertEqual(sum(len(x) for k,x in cuts(s) if ' H' in k),len(s))
        self.assertEqual([len(x) for x in summary(self.rows)],[20,20])
        self.assertEqual(len(list(portfolio(self.rows))),10)

    def test_prior(self):
        f=list(portfolio(self.rows))[1]
        self.assertEqual(f[3],466)
        self.assertEqual([round(x,2) for x in f[4:8]],[118.40,20.38,11.58,-5.10])

    def test_book(self):
        values=list(book(self.rows))
        self.assertEqual(len(values),18)
        self.assertTrue(all(r[7]>=0 and 1<=r[5]<=5 for r in values))

    def test_dec(self):
        self.assertEqual([r[2] for r in extra(self.rows)],[9]*4)

if __name__=='__main__':
    unittest.main()

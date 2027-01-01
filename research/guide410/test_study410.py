import unittest
import study410 as m


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=m.load()
        cls.l=list(m.lf(cls.rows))
        cls.p=list(m.pf(cls.rows))
        cls.g=list(m.gt())

    def test_ids(self):
        for rows,k,n in [(self.l,'LF',111),(self.p,'PF',101),(self.g,'GT',151)]:
            self.assertEqual([x[0] for x in rows],[k+str(i) for i in range(n,n+(10 if k=='PF' else 20))])

    def test_pairing(self):
        self.assertEqual(len(self.rows),10830)
        for t in self.rows:
            self.assertTrue(0<t['size']<=100)
            if t['cut']:
                self.assertTrue(t['start']<t['cut']<t['end'])
            def value(k):
                return m.pnl(t,k,t['size'])
            self.assertEqual(value('Short' if t['side']==1 else 'Long'),value('Basis'))
            self.assertAlmostEqual(value('Long')+value('Short'),value('Basis')+value('beide'))
        self.assertEqual([x[4] for x in self.l[:4]],[0,14,26,40])

    def test_passive(self):
        for side in (-1,1):
            p=100*(1-side*.0002)
            self.assertIsNone(m.fill(side,100,p,102,98))
            self.assertIsNone(m.fill(side,100,100,max(100,p),min(100,p)))
            self.assertEqual(m.fill(side,100,100,102,98),p)

    def test_budget(self):
        for r in self.p:
            self.assertEqual(sum(r[4:7]),1211 if r[1]==1 else 3206)
            self.assertLessEqual(r[7],200)
        for i in (1,2):
            self.assertAlmostEqual(self.p[i][8],1000+self.l[i-1][6])
        self.assertEqual(self.p[4][5],242)

    def test_trend(self):
        for i,n,fast,net in [(0,1990,446,233.266),(10,1449,341,197.480)]:
            a=self.g[i:]
            self.assertEqual(a[0][4:6],[n,fast])
            self.assertAlmostEqual(a[1][7],net,3)
            self.assertAlmostEqual(a[2][7],a[8][7]+a[9][7])
        last={}
        for t in m.s.read('trend.csv'):
            if int(t['replay']):
                self.assertGreater(int(t['start']),last.get(t['coin'],0))
                last[t['coin']]=int(t['end'])

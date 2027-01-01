import unittest
from review import path,read,pd,november

class Tests(unittest.TestCase):
    def test_account(self):
        x=read()
        d=x[(x.cost==1)&x.warm]
        a=list(path(d,2))
        self.assertAlmostEqual(a[-1]['k'],9.532723475)
        self.assertTrue(all(r['weight']==0 for r in a if r['prior']<30))
        self.assertEqual(list(path(d[d.year<2025],2)),[r for r in a if r['start'].year<2025])

    def test_boundary(self):
        g=pd.DataFrame(dict(start=pd.date_range('2022-01-01',periods=32,freq='120min'),
                            symbol='ALGO',limit=1.,maker=1.))
        rows=list(path(g,1))
        self.assertEqual(rows[30]['prior'],29)
        self.assertEqual(rows[31]['weight'],.125)

    def test_nov(self):
        a=november(read())
        self.assertAlmostEqual(a[a.cost==1].net.sum(),-245.273763,places=5)
        self.assertTrue((a[a['size']==0].net==0).all())
        self.assertTrue((a.entry_fee<=0).all())
        self.assertTrue((a.exit_fee<=0).all())

    def test_stress(self):
        z=pd.read_csv('stress.csv')
        s=pd.read_csv('stability.csv')
        for r in z.itertuples():
            year=0 if r.removed=='days' else int(r.removed)
            x,=s[(s.arm=='warm')&(s.symbol==r.symbol)&(s.cost==r.cost)&(s.year==year)].itertuples()
            self.assertAlmostEqual(r.net,x.without_year if year else x.ex3,places=5)

class Forward(unittest.TestCase):
    def test_roll(self):
        from forward import replay
        h=read()
        a=pd.read_csv('../qt541-560/full.csv',parse_dates=['start'])
        a=a[a.start.dt.year==2026]
        out=pd.DataFrame(replay(h,a,2026,'2026-11-30 23:59:59'))
        old=pd.read_csv('../qt541-560/accounts.csv')
        for (k,s),x in out.groupby(['cost','symbol']):
            r,=old[(old.year=='all')&(old.cost==k)&(old.arm=='warm')&(old.symbol==s)].itertuples()
            self.assertAlmostEqual(x.k.iloc[-1],r.kelly,places=6)
            self.assertAlmostEqual(x.f.iloc[-1],r.fixed,places=6)
        with self.assertRaises(ValueError):
            list(replay(h,a,2026,'2026-01-01'))
        with self.assertRaises(ValueError):
            list(replay(h,a.iloc[1:],2026,'2026-11-30 23:59:59'))

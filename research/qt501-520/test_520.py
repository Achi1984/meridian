import unittest
from compare import control,oi_change,pd,analyze

class Check(unittest.TestCase):
    def test_schedule(self):
        t=pd.Timestamp('2026-01-02')
        data={('A',t-pd.Timedelta(minutes=k)):v for k,v in [(0,1),(20,100),(5,90)]}
        self.assertAlmostEqual(oi_change(data,'A',t),-.1)
        self.assertTrue(pd.isna(oi_change(data,'B',t)))

    def test_exclude_date(self):
        self.assertEqual(control('2026-01-01',.5,[('2026-01-01',.5),('2026-01-03',.25),('2026-01-02',.75)]),'2026-01-02')
        self.assertIsNone(control('2026-01-01',.5,[]))

    def test_groups(self):
        d=pd.read_csv('groups.csv')
        for _,g in d.groupby(['feature','cost']):
            self.assertEqual(g.n.sum(),462)
        self.assertEqual(len(d),7*2*4*3)

    def test_pairs(self):
        a=pd.read_csv('pairs.csv')
        self.assertTrue((a.win_pnl>=50).all())
        self.assertTrue((a.loss_pnl.dropna()<0).all())
        self.assertFalse((a.winner.str[:10]==a.loss.str[:10]).any())

    def test_qt500(self):
        a=pd.read_csv('observations.csv').query("symbol=='ALGO'")
        self.assertAlmostEqual(a.pnl.sum(),412.540485,5)

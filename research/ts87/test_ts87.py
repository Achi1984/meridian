import unittest
from replay import *
from gate import check,check_leg,H
from overlap import overlap,allocation

class December(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.v=read_panel()
        cls.r=choose(cls.p,cls.v)
    def test_calendar(self):
        self.assertEqual(self.p.count().sum(),62323)
        self.assertEqual(len(self.r),32)
        self.assertEqual(self.r.groupby('entry').pool.first().tolist(),[85,84,83,79])
        pd.testing.assert_frame_equal(self.r,pd.read_csv(ROOT/'picks.csv',parse_dates=['entry']))
    def test_no_lookahead(self):
        p,v=self.p.copy(),self.v.copy()
        p.loc[p.index>MON[0]]*=3
        v.loc[v.index>=MON[0]]*=1.1
        pd.testing.assert_frame_equal(self.r.iloc[:8],choose(p,v).iloc[:8])
    def test_no_pnl(self):
        legs,weeks=check()
        self.assertTrue(weeks.empty)
        self.assertTrue(legs.active_at_entry.all())
        self.assertEqual(legs.complete_week.sum(),24)
        self.assertEqual(legs.max_gap_h.max(),8)
        self.assertEqual(len(pd.read_csv(ROOT/'funding.csv')),953)
    def test_short_gap_requires_calendar(self):
        e=pd.DataFrame(dict(utc=[H,2*H,3*H],time=[H,2*H,3*H],rate=[0.,0.,0.],mark=[1.,1.,1.]))
        archive=pd.DataFrame(dict(calc_time=e.utc,funding_interval_hours=[1,1,1],last_funding_rate=e.rate))
        self.assertTrue(check_leg(0,3*H,e,archive)['archive_match'])
        self.assertFalse(check_leg(0,3*H,e.drop(1))['archive_match'])
        with self.assertRaises(ValueError):check_leg(0,3*H,e.drop(1),archive)
        with self.assertRaises(ValueError):check_leg(0,3*H,e.drop(2))
    def test_alternatives(self):
        r=overlap(self.r,allocation())
        pd.testing.assert_frame_equal(r,pd.read_csv(ROOT/'overlap.csv'))
        for m,g in r[r.complete].groupby(['model','qf']):
            self.assertEqual(g.overlap_h.sum(),140.75)
            self.assertEqual(g.peak_usdt.max(),3100 if m[1]=='original' else 2000)

from unittest import TestCase
from mfe import inspect_path, summary
from risk51 import Q


class MFE(TestCase):
    def test_strictly_inside(self):
        r=inspect_path({0:100,Q:102,2*Q:110},{},0,[(2*Q,100,10-210*.0014)],14)
        self.assertEqual((r['peak_at'],r['valid_marks'],r['one_pct']),(Q,1,True))
        self.assertAlmostEqual(r['peak_pct'],2-202*.0014)

    def test_partial_realized_before_next_grid(self):
        early=Q+1
        first=2-102*.0007
        last=-4-96*.0007
        r=inspect_path({0:100,Q:98,early:104,2*Q:101,3*Q:92},{},0,
                       [(3*Q,50,last),(early,50,first)],7)
        self.assertEqual(r['peak_at'],2*Q)
        self.assertAlmostEqual(r['peak_net'],first+.5-100.5*.0007)
        self.assertAlmostEqual(r['net'],first+last)

    def test_funding_and_fees(self):
        r=inspect_path({0:100,Q:101,2*Q:100},{Q:.01},0,[(2*Q,100,-1.01-.14)],7)
        self.assertFalse(r['positive'])
        self.assertAlmostEqual(r['peak_net'],1-1.01-201*.0007)

    def test_absent_not_zero(self):
        r=inspect_path({0:100,2*Q:100},{},0,[(2*Q,100,-.14)],7)
        self.assertEqual(r['missing'],1)
        self.assertIsNone(r['positive'])
        self.assertIsNone(r['one_pct'])

    def test_bad_exit(self):
        with self.assertRaises(ValueError):
            inspect_path({0:100,Q:100},{},0,[(Q,100,2)],7)
        with self.assertRaises(ValueError):
            inspect_path({0:100,Q:100},{},0,[(Q,100,-.14)]*2,7)

    def test_aggregate(self):
        rows=[dict(era='early',year=2022,leg='algo',bp=14,valid_marks=1,
                   missing=0,net=v,positive=True,one_pct=True,peak_pct=2)
              for v in [-1,0,2]]
        row=next(x for x in summary(rows) if x['period']=='early' and x['leg']=='rotation')
        self.assertEqual((row['entries'],row['losses'],row['one_pct']),(3,1,1))

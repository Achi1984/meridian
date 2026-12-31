import math
import unittest
from budget import CAP, FIRST, MINUTE, SEED, paired, replay


def trade(arm,start,end,net=0.,known=None):
    return dict(arm=arm,start=start,end=end,known=known or end,side=1,
                entry=100.,qty=SEED[arm][0]/100.,net=net,fees=1.,slippage=.1,funding=-.2)


def minute(i,mark):
    t=FIRST+i*MINUTE
    arms={a:dict(closed=v[1],net=v[2],position=None,mark=mark) for a,v in SEED.items()}
    arms['ALGO-120']['position']=dict(start=FIRST,side=1,entry=100.,qty=10.)
    return dict(ms=t,received_ms=t+2,exchange_ms=t+1,source='test',quality=True,arms=arms)


class TestBudget(unittest.TestCase):
    def test_denial_and_release(self):
        ts=[trade('WLD',1,3),trade('ALGO-240',2,5),trade('ALGO-120',3,5,-2)]
        both=replay(ts,{'ALGO-120':trade('ALGO-120',5,None)})
        self.assertEqual(both['G']['extra_algo_denied'],1)
        self.assertEqual(both['allocations'][2]['G'],0.)
        self.assertAlmostEqual(both['allocations'][2]['U'],100.)
        self.assertAlmostEqual(both['net_delta'],.2)
        for k in ('U','G'):
            self.assertAlmostEqual(both[k]['current_by_arm']['ALGO-120'],CAP)
            self.assertAlmostEqual(both[k]['remaining'],0.)
            self.assertAlmostEqual(both[k]['peak_stress_used'],10.)
            self.assertIsNone(both[k]['worst_open'])

    def test_model_end_does_not_imply_receipt(self):
        rows=[trade('WLD',1,2,-10.,known=4),trade('WLD',4,5),trade('WLD',6,7)]
        x=replay(reversed(rows))
        self.assertEqual(x['allocations'][1]['request'],100.)
        self.assertAlmostEqual(x['allocations'][2]['request'],1/math.sqrt(.94*(.94*.0001+.06*.01)))
        self.assertEqual(x['U']['close_dd'],10.)
        self.assertIsNone(x['U']['current'])

    def test_no_netting_or_double_count(self):
        x=replay([trade('ALGO-240',1,3),trade('WLD',1,2),trade('ALGO-120',1,2)],{})
        self.assertAlmostEqual(x['G']['sum_entries'],CAP)
        self.assertGreater(x['allocations'][2]['G'],x['allocations'][2]['U'])
        self.assertEqual(x['G']['remaining'],10.)
        self.assertEqual(x['G']['extra_algo_denied'],0)

    def test_invalid(self):
        t=trade('ALGO-120',1,4)
        for bad in [dict(t,known=3),dict(t,qty=3.),dict(t,net=float('nan')),dict(t,start=3)]:
            with self.assertRaises(ValueError):
                replay([t,bad])

    def test_paired(self):
        self.assertIsNone(paired([])['observed'])
        r=paired([minute(0,100.),minute(1,90.),minute(2,100.)])
        for k in ('U','G'):
            s=r['observed'][k]
            self.assertEqual(s['lock_minutes'],2)
            self.assertAlmostEqual(s['drawdown'],.1*CAP)
            self.assertAlmostEqual(s['worst_open'],-.1*CAP)
        for bad in [minute(2,100.),dict(minute(1,100.),eligible_for_qf71=False)]:
            with self.assertRaises(ValueError):
                paired([minute(0,100.),bad])

import math
import unittest
from threshold import adaptive, replay, BAR, FEE, HOLD

T=21000*96*BAR


def fixture(high=103.):
    rows=[dict(time=T+j*BAR,open=100.,close=100.,low=99.,high=101.,volume=100.)
          for j in range(-448,40)]
    rows[447].update(open=100.,close=99.5,high=high,volume=150.)
    return rows


class TestThreshold(unittest.TestCase):
    def test_isolated_arms_and_two_percent_boundary(self):
        for high, expected in [(100.49,0),(100.5,1),(101.,2),(101.5,3),(102.,4)]:
            v=replay(fixture(high),{},T,T+BAR)
            self.assertEqual(sum(v[k]['signals'] for k in ('0.5','1','1.5','2')),expected)
            self.assertEqual(v['adaptive']['signals'],int(high>=100.5))

    def test_settlement_sign_and_horizon(self):
        b=fixture()
        b[464].update(open=110.,close=110.,high=111.)
        rates={T:.01,T+4*BAR:.001,T+HOLD:-.002}
        r=replay(b,rates,T,T+HOLD+BAR)['2']
        self.assertAlmostEqual(r['funding'],1.2)
        self.assertAlmostEqual(r['fees'],2100*FEE)
        self.assertAlmostEqual(r['net'],101.2-2100*FEE)
        self.assertAlmostEqual(r['stress'],101.2-4200*FEE)
        self.assertEqual((r['open'],r['closed'],r['wins']),(0,1,1))
        self.assertEqual(r['recent'][0]['exit_time'],T+HOLD)

    def test_open_reserve_and_end_exclusive(self):
        b=fixture()
        q=replay(b,{T+HOLD:.1},T,T+HOLD)['2']
        self.assertEqual((q['open'],q['closed'],q['realized']),(1,0,0))
        self.assertAlmostEqual(q['net'],-1.4)
        self.assertAlmostEqual(q['stress'],-2.8)
        self.assertAlmostEqual(q['dd'],.14)
        b[464]['high']=999
        self.assertEqual(q,replay(b,{},T,T+HOLD)['2'])

    def test_volatility_no_lookahead_and_clamps(self):
        b=fixture()
        self.assertEqual(adaptive(b,448),.005)
        for i in range(347,444):
            b[i]['close']=100.*math.exp(.003*(i%2))
        self.assertAlmostEqual(adaptive(b,448),.012)
        for row in b[444:]:
            row['close']=250.
        self.assertAlmostEqual(adaptive(b,448),.012)
        b[443]['close']=130
        self.assertEqual(adaptive(b,448),.02)

    def test_ignore_overlaps_and_allow_exit_bar_reentry(self):
        b=fixture()
        b[448].update(high=104.,close=99.5,volume=200.)
        b[463].update(high=104.,close=99.5,volume=200.)
        r=replay(b,{},T,T+HOLD+BAR)['2']
        self.assertEqual((r['signals'],r['entries'],r['closed'],r['open']),(3,2,1,1))
        self.assertAlmostEqual(r['position']['qty'],9.986)

    def test_invalid_input_rejected(self):
        b=fixture()
        for bad in ({T:float('nan')},{T+BAR:.001}):
            self.assertRaises(ValueError,replay,b,bad,T,T+BAR)
        self.assertRaises(ValueError,replay,b[348:],{},T,T+BAR)
        b[446]['time']+=BAR
        self.assertRaises(ValueError,replay,b,{},T,T+BAR)

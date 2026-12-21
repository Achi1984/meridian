import unittest
from study import run, BAR, FEE, HOLD
from lab150.threshold import FIXED, replay

T=21000*96*BAR
BASE=110


def fixture(entries=(0,)):
    bars=[dict(time=T+j*BAR,open=100.,close=100.,low=99.,high=101.,volume=100.)
          for j in range(-BASE,130)]
    for i in entries:
        bars[BASE+i-1].update(open=100.,high=103.,close=99.5,volume=200.)
    return bars


class TestRobustness(unittest.TestCase):
    def test_baseline_parity_with_funding_and_open_reserve(self):
        bars=fixture((0,16,40,61,83))
        bars[BASE+16].update(open=108.,high=110.)
        bars[BASE+32].update(open=95.,low=90.)
        rates={T:.02,T+HOLD:-.001,T+48*BAR:.003}
        end=T+90*BAR
        original=replay(bars,rates,T,end)
        for key,cut in FIXED.items():
            r=run(bars,rates,T,end,cut)
            for k in ('signals','net','fees','dd','funding','closed','open','stress','realized'):
                self.assertEqual(r[k],original[key][k])

    def test_no_same_bar_stop_and_gap(self):
        bars=fixture((0,1))
        bars[BASE].update(open=104.,high=112.,close=110.,low=94.)
        bars[BASE+1].update(open=97.,high=101.,low=95.)
        r=run(bars,{},T,T+BAR,.005,True)
        self.assertEqual((r['closed'],r['open']),(0,1))
        r=run(bars,{},T,T+2*BAR,.005,True)
        self.assertEqual((r['trailing_exits'],r['open']),(1,0))
        self.assertAlmostEqual(r['net'],1000/104*(97-104-FEE*(97+104)))

    def test_stop_ratchet_and_hard_cap(self):
        bars=fixture()
        bars[BASE].update(close=110.,high=110.)
        for i in range(1,17):
            bars[BASE+i].update(open=110.,low=109.,high=111.,close=110.)
        bars[BASE+16].update(low=85.)
        r=run(bars,{},T,T+17*BAR,.005,True)
        self.assertEqual(r['removed'][0]['reason'],'time')
        self.assertAlmostEqual(r['net'],100-2100*FEE)
        bars[BASE+1].update(low=95.)
        r=run(bars,{},T,T+17*BAR,.005,True)
        self.assertEqual(r['removed'][0]['exit_time'],T+BAR)
        self.assertGreater(r['net'],0)

    def test_delete_three_winners_no_substitute(self):
        bars=fixture((0,4,21,42,63,84))
        for i,price in enumerate((112,105,109,91,103)):
            bars[BASE+i*21+16].update(open=price,low=90.,high=114.)
        r=run(bars,{},T,T+101*BAR,.01)
        self.assertEqual(r['closed'],5)
        self.assertEqual([x['at'] for x in r['removed']],[T,T+42*BAR,T+21*BAR])
        loss=-90-1910*FEE
        profit=30-2030*FEE
        self.assertAlmostEqual(r['without3'],loss+profit)
        self.assertAlmostEqual(r['stress_without3'],loss+profit-3940*FEE)
        resized=run(fixture(),{},T,T+BAR,.01)
        self.assertEqual(resized['removed'],[])
        self.assertEqual(resized['net'],resized['resized_without3'])
        self.assertAlmostEqual(r['resized_without3'],loss+profit*(1000+loss)/1000)

    def test_partial_removal_no_negative_winners(self):
        bars=fixture((0,21))
        bars[BASE+16].update(open=106.,high=110.)
        r=run(bars,{},T,T+38*BAR,.02)
        self.assertEqual(len(r['removed']),1)
        self.assertAlmostEqual(r['without3'],-1.4)
        self.assertAlmostEqual(r['stress_without3'],-2.8)

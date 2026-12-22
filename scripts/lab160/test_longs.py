import unittest
from longs import run, BAR, HOUR, HOLD
from lab150 import threshold

T=21000*96*BAR
BASE=112


def fixture(entries=(0,)):
    bars=[dict(time=T+j*BAR,open=100.,close=100.,low=99.,high=101.,volume=100.)
          for j in range(-BASE,96)]
    for i in entries:
        bars[BASE+i-1].update(high=103.,close=99.5,volume=200.)
    return bars


class LongTest(unittest.TestCase):
    def test_parity_and_each_hour(self):
        bars=fixture((0,16,40,61,83))
        bars[BASE+16].update(open=108.,high=110.)
        bars[BASE+32].update(open=95.,low=90.)
        rates={T:.02,T+HOLD:-.001,T+48*BAR:.003}
        end=T+22*HOUR
        result=run(bars,rates,T,end)
        for h in range(1,23):
            ref=threshold.replay(bars,rates,T,T+h*HOUR)
            for key,source in [('adaptive','adaptive'),('fixed','1.5')]:
                for field in ('net','stress'):
                    curve='curve' if field=='net' else 'stress_curve'
                    self.assertEqual(len(result[key][curve]),22)
                    self.assertEqual(result[key][curve][h-1],ref[source][field])
        self.assertEqual(result['fixed']['open'],1)
        self.assertEqual(result['fixed']['closed'],4)
        self.assertLess(result['fixed']['without3'],result['fixed']['net'])
        self.assertAlmostEqual(sum(result['fixed']['top3']),result['fixed']['net']-result['fixed']['without3'])

    def test_regime_cutoff_and_adaptive_floor(self):
        bars=fixture()
        bars[BASE-1]['high']=101.
        bars[BASE-4]['close']=101.
        r=run(bars,{},T,T+HOUR)
        self.assertEqual([r[k]['open'] for k in ('fixed','regime','adaptive','both')],[0,0,1,0])
        bars[BASE-5]['close']=100.1
        r=run(bars,{},T,T+HOUR)
        self.assertEqual(r['both']['open'],1)
        bars[BASE-1]['high']=103.
        r=run(bars,{},T,T+HOUR)
        self.assertEqual(r['fixed'],r['regime'])
        self.assertEqual(r['fixed']['open'],1)
        bars[BASE-101]['close']=101.
        self.assertEqual(run(bars,{},T,T+HOUR)['regime']['open'],0)

    def test_require_complete_hours(self):
        with self.assertRaises(ValueError):
            run(fixture(),{},T,T+BAR)

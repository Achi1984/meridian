from datetime import datetime, timezone
import unittest

from top100_runner_coverage import DAY, STEP
from top100_runner_early import compare, measured, update, reference_diagnostic
from top100_runner_paper import advance
from test_top100_runner_paper import feed

T = 1800000000000
def iso(at):
    return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()


def tape(end):
    return [[end-(15-i)*STEP, 1, (1.04 if i==14 else 1), 300 if i>=12 else 100]
            for i in range(15)]


def member():
    return dict(rank=25,exchange='okx',symbol='ALGO-USDT',closes={},firstSignalAt=None)


class EarlyRunnerTest(unittest.TestCase):
    def test_closed_contiguous_panels_only_and_independent_volume_gate(self):
        bars = tape(T)
        self.assertTrue(measured(bars+[[T,1,100,10000]],T)['passRule'])
        self.assertIsNone(measured(bars[:8]+bars[9:],T))
        self.assertIsNone(measured(bars+[bars[-1]],T))
        bars[-1][3]=0
        bars[-2][3]=1
        self.assertFalse(measured(bars,T)['passRule'])

    def test_prospective_clock_no_historical_fill_and_same_market_comparison(self):
        at = T-2*STEP-1
        study = {}
        m = member()
        r = dict(observedAt=iso(at),assets=[dict(id='algorand',rank=25,fresh=True,
                 rankObservedAt=iso(at),intervals={'market':dict(m,base='ALGO',quote='USDT')})])
        src = dict(observations=dict(series={'algorand':dict(m,quote='USDT',bars=tape(T))}))
        def step(now, events=()):
            r['observedAt']=iso(now)
            return update(study,src,r,events,'rev',now,lambda:now,feed(now),advance,{})
        first = step(at)
        self.assertEqual(first['latestScan']['status'],'registeredForNextBoundary')
        self.assertEqual(first['decisions'],0)
        at = T+42_000
        def event(exchange,at):
            return dict(id='algorand',type='breakout',rank=25,detectedAt=iso(at),
                        market=dict(exchange=exchange,symbol='ALGO-USDT',quote='USDT'))
        current = step(at,[event('binance',T+1000)])
        self.assertEqual((current['decisions'],current['executableQuotes'],current['open']),(1,1,1))
        row, = current['active']['signalsAndRunners']
        self.assertIsNone(row['breakoutAt'])
        self.assertEqual(row['earlyAt'],at)
        duplicate = step(at+1000,[event('okx',T+1000)])
        self.assertEqual(duplicate['latestScan']['duplicatePanels'],1)
        self.assertEqual(duplicate['decisions'],1)
        self.assertEqual(duplicate['active']['signalsAndRunners'][0]['breakoutAt'],T+1000)

    def test_false_alarm_requires_complete_window_and_early_timing_requires_known_prefix(self):
        m = dict(member(), startPrice=1,closes={str(i):1 for i in range(288)},
                 earlyWarning={'observedAt':T+4*STEP},firstSignalAt=T+10*STEP)
        w=dict(startAt=T,endAt=T+DAY,registeredAt=T-1,rankRevision='rev',assets={'algorand':m})
        self.assertEqual(compare(w,T+DAY)['early']['falseAlarmNo20'],1)
        del m['closes']['3']
        self.assertEqual(compare(w,T+DAY)['early']['pendingOrIncomplete'],1)
        m['closes']['7']=1.21
        result=compare(w,T+DAY)
        self.assertEqual(result['early']['timingUnknown'],1)
        self.assertEqual(result['breakout']['atOrAfter20'],1)
        m['closes']['3']=1
        self.assertEqual(compare(w,T+DAY)['early']['before20'],1)

    def test_historical_replay_is_labeled_and_never_opens_a_position(self):
        m=dict(member(),asset='starknet',firstObservedThresholdAt=T,
               firstSignalAt=T+5000,moveAtSignalPct=26)
        src=dict(observations=dict(series={'starknet':dict(m,quote='USDT',bars=tape(T))}))
        r=reference_diagnostic(dict(startAt=T-STEP,runners=[m]),src)
        self.assertEqual(r['idealQualifyingBar']['barEnd'],T)
        self.assertFalse(r['usableAsForwardResult'])

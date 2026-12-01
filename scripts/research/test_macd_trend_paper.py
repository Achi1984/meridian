import copy
import math
import unittest
from unittest.mock import patch

import macd_trend_paper as m
from macd_cross_replay import crossover_signals

B = m.BAR
H = m.HOUR
T = 7200 * H


def bars(start, end):
    return [[t, 100, 103, 97, 100] for t in range(start, end, B)]


def initial():
    with patch.object(m, "window_rows", side_effect=bars), patch.object(m, "clock", return_value=T+900):
        return m.update(None, T)


def quote(at, price):
    return dict(at=at, observedAt=at+1, bid=price-.1, ask=price+.1)


class TrendTest(unittest.TestCase):
    def test_exact_parent_signal_sequence_and_completed_utc_hours(self):
        candles = bars(T, T+600*B)
        for i,row in enumerate(candles):
            row[4] = 100+math.sin(i/9)
        state={"tail":[]}
        actual={}
        for i,row in enumerate(candles):
            side=m.feed(state,row)
            if i>=200 and side:
                actual[row[0]+B]=side
        self.assertEqual(actual,crossover_signals(candles))
        partial=bars(T-4*H,T+3*B)
        partial[15][4]=99
        partial[-1][4]=102
        self.assertEqual(m.regime(partial,T+3*B,-1),(-.01,True))
        self.assertFalse(m.regime(partial,T+3*B,1)[1])
        for price,side in [(100.26,1),(99.74,-1)]:
            partial[15][4]=price
            self.assertFalse(m.regime(partial,T+3*B,side)[1])

    def test_causal_gaps_reversals_and_forced_end(self):
        s=initial()
        self.assertEqual(s["end"]-s["start"],56*24*H)
        def step(close, side, accept, price, gap=False):
            decision=close+100
            q=quote(decision,price)
            with patch.object(m,"clock",return_value=decision), patch.object(m,"window_rows",side_effect=bars), \
                 patch.object(m,"fresh_quote",return_value=q) as observed, \
                 patch.object(m,"feed",return_value=side), patch.object(m,"regime",return_value=(.01,accept)):
                m.update(s,close)
            return observed.call_count,q
        calls,_=step(s["start"],1,True,100)
        self.assertEqual(calls,0)
        _,entry=step(T+2*B,1,True,100)
        _,exit_book=step(T+3*B,-1,False,103)
        expected=m.net(1,entry,exit_book,m.IMPACT)
        self.assertAlmostEqual(s["controlNetBeforeFunding"],expected)
        self.assertEqual(s["filteredNetBeforeFunding"],expected)
        step(T+4*B,1,True,104)
        self.assertEqual(s["filteredNetBeforeFunding"],expected)
        self.assertEqual(s["acceptedIntervals"],1)
        step(T+6*B,-1,False,102)
        self.assertEqual(s["missedBars"],1)
        self.assertEqual(s["unresolvedIntervals"],2)
        self.assertEqual(len(s["intervals"]),4)
        s["cursor"]=s["end"]-B
        step(s["end"],0,False,100)
        self.assertEqual(s["phase"],"complete")
        self.assertIsNone(s["openInterval"])
        self.assertIsNone(m.update(s,s["end"]+B))
        self.assertNotIn("intervals",m.report(s))

    def test_duplicates_and_quote_receipt_boundaries(self):
        s=initial()
        prior=copy.deepcopy(s)
        self.assertIsNone(m.update(s,T))
        self.assertEqual(s,prior)
        for row in [dict(at=T-1,observedAt=T,bid=100,ask=100),
                    dict(at=T,observedAt=T+B,bid=100,ask=100),
                    dict(at=T+1,observedAt=T,bid=100,ask=100)]:
            with patch.object(m,"book",return_value=row):
                self.assertIsNone(m.fresh_quote(T,T+B))
        with patch.object(m,"book",side_effect=[ValueError(),quote(T,100)]):
            self.assertEqual(m.fresh_quote(T,T+B),quote(T,100))

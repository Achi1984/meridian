import unittest
from unittest.mock import patch

import btc_scalp_paper as scalp
import fib_confirmation_forward as confirmation
import fib_swing
import macd_trend_paper as trend
import okx_rejection_paper as rejection
from test_fib_confirmation_forward import bar, quote
from test_macd_trend_paper import bars, initial, T, B, quote as trend_quote


class Retirement(unittest.TestCase):
    def test_scalp_exits_prior_arm_without_reopening_breakout(self):
        minute = scalp.M
        old = dict(start=21*minute, cursor=25*minute, balance=1000., closed=0,
                   trades=[], nextEntry=0, minutes=4,
                   position=dict(at=24*minute, side=1, entry=100.))
        candles = {t*minute:(100, 103, 99, 102, 3) for t in range(35)}
        with patch.object(scalp, "candles", return_value=candles), patch.object(scalp, "signal") as signal:
            result = scalp.report(old, 30*minute, allow_entries=False)
        signal.assert_not_called()
        self.assertEqual((result["closed"], result.get("position")), (1, None))
        self.assertEqual(result["coverage"]["entries"], 0)
        self.assertEqual(scalp.report(result, 31*minute, allow_entries=False)["cursor"], 30*minute)

    def test_flat_fib_freezes_cursor(self):
        prior = {"cursor": 200, "arms": {"fib": {"closed": 5}}}
        with patch.object(fib_swing, "candles") as candles:
            result = fib_swing.report(prior, 300, allow_entries=False)
        candles.assert_not_called()
        self.assertEqual(result, dict(prior, phase="archived"))

    def test_confirmation_retains_immediate_and_rejects_pending_entry(self):
        state = confirmation.new_report(confirmation.BAR+20)
        start = state["start"]
        setup = dict(side="buy", stop="95")
        candles = [bar(start)]
        confirmation.advance(state, candles, setup, quote(start), start+900)
        close = start+confirmation.BAR
        candles.append(bar(close, "105", "99", "104"))
        confirmation.advance(state, candles, setup, quote(close), close+900, allow_entries=False)
        candidate, = state["candidates"]
        self.assertEqual(candidate["immediate"]["state"], "open")
        self.assertEqual(candidate["confirmed"]["reason"], "archived_before_confirmation")
        close += confirmation.BAR
        candles.append(bar(close, "115", "99", "114"))
        confirmation.advance(state, candles, setup, quote(close), close+900, allow_entries=False)
        self.assertEqual(candidate["immediate"]["reason"], "target")

    def test_macd_crossover_settles_without_reversal(self):
        state = initial()
        state["openInterval"] = dict(signalClose=T, side=1, accepted=True, entry=trend_quote(T,100))
        boundary = T+2*B
        with patch.object(trend,"window_rows",side_effect=bars), patch.object(trend,"feed",return_value=-1), \
             patch.object(trend,"clock",return_value=boundary+100), patch.object(trend,"fresh_quote",return_value=trend_quote(boundary,102)):
            trend.update(state, boundary, allow_entries=False)
        self.assertIsNone(state["openInterval"])
        self.assertEqual(state["completedIntervals"], 1)
        self.assertEqual(state["archiveStatus"], "archived")

    def test_rejection_admission_boundary_preserves_only_booked_fill(self):
        start, bar_ms = rejection.START, rejection.BAR
        candles = {start+i*bar_ms:(100,101,95,100) for i in range(-360, 4)}
        candles[start] = (101,105,98,99)
        candles[start+2*bar_ms] = (100,110,80,99)
        def replay(cutoff):
            return rejection.evaluate({"BTC":candles}, {"BTC":[]}, False, start+4*bar_ms,
                                      entry_cutoff=cutoff)
        self.assertEqual(replay(start+bar_ms)["closed"], 0)
        after = replay(start+2*bar_ms)
        self.assertEqual((after["closed"], after["open"]), (1, 0))

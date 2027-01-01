import unittest
from dataclasses import replace

from closed_candle_confluence import BAR_MS, CUTOFF_MS
from pt04_exit import (Entry, Quote, Funding, compare, break_even_quote,
                      HORIZON_MS, FEE_RATE, EXIT_SLIP)

START = CUTOFF_MS - 2 * HORIZON_MS


def entry(side="LONG"):
    return Entry("BTC-USDT-SWAP", START, side, 100., 2., 2.)


def quotes(e, values=()):
    """Set executable side; fill rest at entry plus signed 0.50R."""
    s = 1 if e.side == "LONG" else -1
    levels = list(values) + [100. + s] * (16 - len(values))
    return tuple(Quote(e.time_ms+(i+1)*BAR_MS,
                       p if s == 1 else p-.02, p+.02 if s == 1 else p)
                 for i, p in enumerate(levels))


def match(e, values=(), events=()):
    return compare(e, quotes(e, values), events, data_kind="synthetic")


class PT04Tests(unittest.TestCase):
    def assert_accounting(self, result, e):
        self.assertAlmostEqual(sum(f.qty for f in result.fills), e.qty)
        self.assertAlmostEqual(result.net, result.gross-result.fees-result.funding)
        for f in result.fills:
            side = 1 if e.side == "LONG" else -1
            self.assertAlmostEqual(f.execution_price, f.trigger_quote*(1-side*EXIT_SLIP))
            self.assertAlmostEqual(f.gross, side*f.qty*(f.execution_price-e.price))
            self.assertAlmostEqual(f.entry_fee, f.qty*e.price*FEE_RATE)
            self.assertAlmostEqual(f.exit_fee, f.qty*f.execution_price*FEE_RATE)

    def test_exact_cost_aware_break_even_long_and_short(self):
        for side, s in (("LONG", 1), ("SHORT", -1)):
            with self.subTest(side=side):
                e = entry(side)
                f = Funding(e.time_ms+BAR_MS, .03)
                level = break_even_quote(e.price, side, f.cost_per_unit)
                result = match(e, (100+2*s, level, 100.), (f,))
                self.assertEqual(result.cost_aware.fills[-1].reason, "runner_stop")
                self.assertAlmostEqual(result.cost_aware.fills[-1].net, 0)
                self.assertLess(result.raw_entry.fills[-1].net, 0)
                self.assertGreater(result.net_difference, 0)
                self.assert_accounting(result.cost_aware, e)
                self.assert_accounting(result.raw_entry, e)
                self.assertEqual(result.cost_aware.fills[0], result.raw_entry.fills[0])
                self.assertEqual(result.entry, e)
                self.assertFalse(result.execution_authorized)

    def test_adverse_gap_can_lose_despite_break_even_stop(self):
        for side, s in (("LONG", 1), ("SHORT", -1)):
            e = entry(side)
            result = match(e, (100+2*s, 100-1*s))
            self.assertLess(result.cost_aware.fills[-1].net, 0)
            self.assertEqual(result.raw_entry, result.cost_aware)
            self.assertEqual(result.cost_aware.fills[-1].trigger_quote, 100-1*s)

    def test_no_tp1_uses_same_initial_stop(self):
        for side, s in (("LONG", 1), ("SHORT", -1)):
            e = entry(side)
            result = match(e, (100-3*s,))
            self.assertEqual(result.raw_entry, result.cost_aware)
            self.assertEqual(result.raw_entry.fills[0].reason, "initial_stop")
            self.assertEqual(result.raw_entry.fills[0].qty, e.qty)

    def test_no_tp1_horizon_exit(self):
        e = entry()
        result = match(e)
        self.assertEqual(result.raw_entry, result.cost_aware)
        self.assertEqual(result.raw_entry.fills[0].reason, "horizon")

    def test_t2_exit_common_when_no_stop(self):
        e = entry()
        result = match(e, (102., 106.))
        self.assertEqual(result.raw_entry, result.cost_aware)
        self.assertEqual(tuple(f.reason for f in result.cost_aware.fills), ("tp1", "tp2"))

    def test_funding_only_charged_while_open(self):
        e = entry()
        events = (Funding(START+BAR_MS, .04), Funding(START+2*BAR_MS, .06),
                  Funding(START+3*BAR_MS, .5))
        result = match(e, (102., 106.), events)
        self.assertAlmostEqual(result.cost_aware.funding, 2*.04+.06)
        self.assertEqual(result.raw_entry, result.cost_aware)

    def test_not_using_later_funding_to_trigger_before_it_posts(self):
        e = entry()
        result = match(e, (102., 100.25, 106.), (Funding(START+3*BAR_MS, .1),))
        self.assertEqual(result.cost_aware.fills[-1].reason, "tp2")

    def test_new_funding_tightens_runner(self):
        e = entry()
        events = (Funding(START+2*BAR_MS, .25),)
        level = break_even_quote(100., e.side, .25)
        result = match(e, (102., level, 100.), events)
        self.assertAlmostEqual(result.cost_aware.fills[-1].net, 0)
        self.assertGreater(result.net_difference, 0)

    def test_funding_credit_does_not_loosen_existing_runner_stop(self):
        e = entry()
        old_level = break_even_quote(100., e.side, 0.)
        result = match(e, (102., old_level, 100.), (Funding(START+2*BAR_MS, -.1),))
        self.assertEqual(result.cost_aware.fills[-1].reason, "runner_stop")
        self.assertAlmostEqual(result.cost_aware.fills[-1].net, .1)

    def test_favorable_funding_before_tp1_cannot_loosen_runner_beyond_entry(self):
        for side, s in (("LONG", 1), ("SHORT", -1)):
            with self.subTest(side=side):
                e = entry(side)
                event = Funding(START+BAR_MS, -.5)
                level = break_even_quote(e.price, side, event.cost_per_unit)
                self.assertLess(s*(level-e.price), 0)
                result = match(e, (100+2*s, 100.), (event,))
                self.assertEqual(result.raw_entry, result.cost_aware)
                self.assertEqual(result.cost_aware.fills[-1].reason, "runner_stop")
                self.assertGreater(result.cost_aware.fills[-1].net, 0)

    def test_fail_closed_none_and_malformed_sequences(self):
        e, rows = entry(), quotes(entry())
        for data, funding in ((None, ()), (rows, None), ({1: 2}, ()),
                              (rows, {"time_ms": 1}), (rows, [None])):
            with self.subTest(data_type=type(data).__name__, funding_type=type(funding).__name__):
                with self.assertRaises(ValueError):
                    compare(e, data, funding, data_kind="synthetic")

    def test_fail_closed_missing_duplicate_crossed_and_future_quotes(self):
        e, rows = entry(), quotes(entry())
        for data in (rows[:-1], rows[:3]+rows[4:], rows[:3]+(rows[2],)+rows[3:],
                     (replace(rows[0], ask=99.),)+rows[1:],
                     (replace(rows[0], bid=float("nan")),)+rows[1:],
                     (replace(rows[0], bid=10**400),)+rows[1:],
                     rows+(Quote(CUTOFF_MS, 100., 100.02),)):
            with self.subTest(data=len(data)):
                with self.assertRaises(ValueError):
                    compare(e, data, (), data_kind="synthetic")

    def test_fail_closed_real_data_2027_funding_and_invalid_entry(self):
        e, rows = entry(), quotes(entry())
        with self.assertRaises(ValueError):
            compare(e, rows, (), data_kind="historical")
        with self.assertRaises(ValueError):
            compare(replace(e, time_ms=CUTOFF_MS-HORIZON_MS), rows, (), data_kind="synthetic")
        with self.assertRaises(ValueError):
            compare(e, rows, (Funding(CUTOFF_MS, 0.),), data_kind="synthetic")
        with self.assertRaises(ValueError):
            compare(replace(e, qty=True), rows, (), data_kind="synthetic")
        with self.assertRaises(ValueError):
            compare(replace(e, instrument=[]), rows, (), data_kind="synthetic")
        with self.assertRaises(ValueError):
            compare(replace(e, price=1e15, risk_distance=1e-12), rows, (), data_kind="synthetic")


if __name__ == "__main__":
    unittest.main()

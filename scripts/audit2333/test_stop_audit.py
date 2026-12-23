import unittest
from stop_audit import Bar, MIN, HOLD_H, run_short, stop_fill

T0 = 86400 * 100  # UTC-00-Einstieg
END = T0 + HOLD_H * 3600


def series(overrides=None, drop=(), price=100.0):
    overrides = overrides or {}
    out = []
    for t in range(T0, END + MIN, MIN):
        if t in drop:
            continue
        o, h, l, c = overrides.get(t, (price, price, price, price))
        out.append(Bar(t, o, h, l, c))
    return out


class StopTests(unittest.TestCase):
    def test_hold_without_trigger(self):
        r = run_short(series(), T0, bp_side=10)
        self.assertTrue(r.valid and not r.stopped)
        self.assertAlmostEqual(r.net, -0.2)  # nur Kosten 2*100*10bp

    def test_exact_threshold_triggers(self):
        t = T0 + 600 * MIN
        b = series({t: (100, 110.0, 100, 105), t + MIN: (105, 105, 105, 105)})
        r = run_short(b, T0, bp_side=0)
        self.assertTrue(r.stopped)
        self.assertAlmostEqual(r.exit_price, 110.0)
        self.assertAlmostEqual(r.gross, -10.0)
        self.assertEqual(r.exit_t, t + MIN)

    def test_just_below_threshold_no_stop(self):
        t = T0 + 600 * MIN
        r = run_short(series({t: (100, 109.99, 100, 100)}), T0, bp_side=0)
        self.assertFalse(r.stopped)

    def test_trigger_in_entry_minute(self):
        b = series({T0: (100, 111, 100, 105)})
        r = run_short(b, T0, bp_side=0)
        self.assertTrue(r.stopped)
        self.assertEqual(r.exit_t, T0 + MIN)

    def test_gap_open_above_threshold_uses_open(self):
        t = T0 + 300 * MIN
        b = series({t: (118, 120, 117, 119), t + MIN: (115, 116, 114, 115)})
        r = run_short(b, T0, bp_side=0)
        self.assertAlmostEqual(r.exit_price, 118.0)

    def test_follow_open_higher_wins(self):
        t = T0 + 300 * MIN
        b = series({t: (100, 111, 100, 110), t + MIN: (125, 126, 124, 125)})
        r = run_short(b, T0, bp_side=0)
        self.assertAlmostEqual(r.exit_price, 125.0)

    def test_stress_uses_trigger_high(self):
        t = T0 + 300 * MIN
        b = series({t: (100, 130, 100, 110), t + MIN: (111, 112, 111, 111)})
        base = run_short(b, T0, bp_side=0)
        st = run_short(b, T0, bp_side=0, stress=True)
        self.assertAlmostEqual(base.exit_price, 111.0)
        self.assertAlmostEqual(st.exit_price, 130.0)
        self.assertLess(st.net, base.net)
        self.assertEqual(stop_fill(110, 100, 105, 109, True), 110)

    def test_gap_in_minutes_invalid(self):
        r = run_short(series(drop={T0 + 50 * MIN}), T0)
        self.assertFalse(r.valid)

    def test_missing_follow_minute_invalid(self):
        t = END
        # Trigger in der letzten Minute vor Haltende ohne Folgeminute
        b = [x for x in series({END - MIN: (100, 115, 100, 100)}) if x.t <= END - MIN]
        self.assertFalse(run_short(b, T0).valid)

    def test_only_first_stop_counts(self):
        t = T0 + 100 * MIN
        b = series({t: (100, 111, 100, 100), t + MIN: (100, 150, 100, 100)})
        r = run_short(b, T0, bp_side=0)
        self.assertEqual(r.exit_t, t + MIN)
        self.assertAlmostEqual(r.exit_price, 110.0)

    def test_stop_off_ignores_spike(self):
        t = T0 + 100 * MIN
        r = run_short(series({t: (100, 200, 100, 100)}), T0, stop=False, bp_side=0)
        self.assertFalse(r.stopped)
        self.assertAlmostEqual(r.gross, 0.0)


class FundingTests(unittest.TestCase):
    def test_funding_at_entry_excluded(self):
        r = run_short(series(), T0, {T0: 0.01}, bp_side=0)
        self.assertAlmostEqual(r.funding, 0.0)

    def test_funding_after_entry_included(self):
        r = run_short(series(), T0, {T0 + 8 * 3600: 0.001}, bp_side=0)
        self.assertAlmostEqual(r.funding, 0.1)  # 1 Stück * 100 * 0,001

    def test_negative_rate_costs_short(self):
        r = run_short(series(), T0, {T0 + 8 * 3600: -0.001}, bp_side=0)
        self.assertAlmostEqual(r.funding, -0.1)

    def test_funding_exactly_at_stop_exit_included_after_excluded(self):
        t = T0 + 100 * MIN
        b = series({t: (100, 111, 100, 100)})
        exit_t = t + MIN
        s = {exit_t: 0.001, exit_t + 8 * 3600: 0.5, t: 0.001}
        r = run_short(b, T0, s, bp_side=0)
        self.assertEqual(r.exit_t, exit_t)
        # Nur exit_t und t zählen (beide <= Ausstieg); danach nichts.
        qty = 100 / 100.0
        self.assertAlmostEqual(r.funding, qty * 100 * 0.001 * 2)

    def test_funding_after_stop_ignored(self):
        t = T0 + 100 * MIN
        b = series({t: (100, 111, 100, 100)})
        r = run_short(b, T0, {t + 2 * MIN: 0.9}, bp_side=0)
        self.assertAlmostEqual(r.funding, 0.0)

    def test_funding_exactly_at_hold_exit_included(self):
        r = run_short(series(), T0, {END: 0.002}, bp_side=0)
        self.assertAlmostEqual(r.funding, 0.2)


class CostTests(unittest.TestCase):
    def test_double_cost_stress(self):
        a = run_short(series(), T0, bp_side=10)
        b = run_short(series(), T0, bp_side=20)
        self.assertAlmostEqual(a.fees, 0.2)
        self.assertAlmostEqual(b.fees, 0.4)


if __name__ == "__main__":
    unittest.main()

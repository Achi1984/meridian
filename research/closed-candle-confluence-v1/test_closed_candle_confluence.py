import json
import unittest
from dataclasses import replace
from closed_candle_confluence import BAR_MS, DAY_MS, CUTOFF_MS, Candle, snapshot

VENUE = "fixture"
INSTRUMENT = "BTC-USDT-SWAP"
START = CUTOFF_MS - 10 * DAY_MS


def fixture(side=1, n=289):
    rows = []
    for i in range(n):
        p = 300 + side * i * .1
        o = p - side * .04
        c = p + side * .04
        hi, lo = max(o, c) + .03, min(o, c) - .03
        start = START + i * BAR_MS
        rows.append(Candle(VENUE, INSTRUMENT, start, start + BAR_MS,
                           start + BAR_MS + 10, True, o, hi, lo, c, 100.))
    r = rows[-1]
    c = r.close + side * 3
    rows[-1] = replace(r, close=c, high=max(c, r.open) + .03,
                       low=min(c, r.open) - .03, base_volume=200.)
    return rows


def snap(rows, **kwargs):
    args = dict(decision_ms=rows[-1].available_ms, data_kind="synthetic",
                venue=VENUE, instrument=INSTRUMENT)
    args.update(kwargs)
    return snapshot(rows, **args)


class ContractTests(unittest.TestCase):
    def test_long_short_and_json(self):
        for side, expected in [(1, "LONG"), (-1, "SHORT")]:
            packet = snap(fixture(side))
            self.assertEqual(packet["research_label"], expected)
            self.assertEqual(packet[expected.lower() + "_score"], 100)
            self.assertFalse(packet["execution_authorized"])
            json.dumps(packet, allow_nan=False)

    def test_deterministic(self):
        rows = fixture()
        self.assertEqual(snap(rows), snap(list(rows)))

    def test_relative_volume_uses_prior_only(self):
        self.assertEqual(snap(fixture())["features"]["relative_volume_20"], 2)

    def test_midnight_resets_vwap(self):
        rows = fixture()
        last = rows[-1]
        f = snap(rows)["features"]
        self.assertAlmostEqual(f["session_vwap_approx"], (last.high+last.low+last.close)/3)

    def test_prior_range_strict_break(self):
        rows = fixture()
        boundary = max(r.high for r in rows[-21:-1])
        rows[-1] = replace(rows[-1], close=boundary, open=boundary-.01)
        packet = snap(rows)
        self.assertFalse(packet["long_factors"]["prior_range_break"])
        self.assertEqual(packet["research_label"], "SKIP")

    def test_point_in_time_future_rejection(self):
        rows = fixture()
        earlier = rows[:-1]
        self.assertEqual(snap(earlier)["bar_end_ms"], earlier[-1].end_ms)
        # Later information cannot be supplied to an earlier decision.
        with self.assertRaises(ValueError):
            snap(rows, decision_ms=earlier[-1].available_ms)
        changed = replace(rows[-1], close=rows[-1].high)
        with self.assertRaises(ValueError):
            snap(rows[:-1] + [changed], decision_ms=earlier[-1].available_ms)

    def test_reject_open_and_late_data(self):
        rows = fixture()
        for bad in [replace(rows[-1], final=False),
                    replace(rows[-1], available_ms=rows[-1].end_ms+10000)]:
            with self.assertRaises(ValueError):
                snap(rows[:-1] + [bad], decision_ms=rows[-1].available_ms)
        with self.assertRaises(ValueError):
            snap(rows, decision_ms=rows[-1].end_ms-1)

    def test_observation_metadata_required(self):
        rows = fixture()
        with self.assertRaises(ValueError):
            snap(rows[:-1] + [replace(rows[-1], available_ms=rows[-1].end_ms-1)])

    def test_gap_duplicate_out_of_order(self):
        rows = fixture()
        for bad in [rows[:100]+rows[101:], rows[:100]+[rows[99]]+rows[100:],
                    rows[:100]+[rows[101], rows[100]]+rows[102:]]:
            with self.assertRaises(ValueError):
                snap(bad)

    def test_invalid_fields(self):
        rows = fixture()
        for bad in [replace(rows[-1], high=rows[-1].low),
                    replace(rows[-1], close=float("nan")), replace(rows[-1], base_volume=-1),
                    replace(rows[-1], base_volume=True), replace(rows[-1], close=10**400),
                    replace(rows[-1], instrument="ETH-USDT-SWAP"),
                    replace(rows[-1], end_ms=rows[-1].end_ms+1)]:
            with self.assertRaises(ValueError):
                snap(rows[:-1] + [bad])

    def test_warmup_and_partial_initial_session(self):
        rows = fixture()
        for bad in [rows[:249], rows[1:]]:
            with self.assertRaises(ValueError):
                snap(bad)

    def test_stale(self):
        rows = fixture()
        with self.assertRaises(ValueError):
            snap(rows, decision_ms=rows[-1].end_ms+BAR_MS)

    def test_zero_volume_and_flat_candle_skip(self):
        rows = fixture()
        r = rows[-1]
        for last in [replace(r, base_volume=0),
                     replace(r, open=r.close, high=r.close, low=r.close)]:
            self.assertEqual(snap(rows[:-1]+[last])["research_label"], "SKIP")

    def test_missing_rvol_baseline(self):
        rows = [replace(r, base_volume=0) for r in fixture()[:-1]] + fixture()[-1:]
        pkt = snap(rows)
        self.assertIsNone(pkt["features"]["relative_volume_20"])
        self.assertEqual(pkt["research_label"], "SKIP")

    def test_protected_scope_and_fixture_only(self):
        rows = fixture()
        for extra in [dict(decision_ms=CUTOFF_MS), dict(data_kind="historical")]:
            with self.assertRaises(ValueError):
                snap(rows, **extra)

    def test_wick_fractions(self):
        f = snap(fixture())["features"]
        self.assertAlmostEqual(f["body_fraction"]+f["upper_wick_fraction"]+f["lower_wick_fraction"], 1)


if __name__ == "__main__":
    unittest.main()

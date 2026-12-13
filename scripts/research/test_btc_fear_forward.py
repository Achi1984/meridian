import unittest

from btc_fear_forward import at_four, episodes, evaluate, index_by_day, settle, HOUR


def values(pairs):
    return dict(pairs)


class FearForward(unittest.TestCase):
    def test_episode_already_running_at_activation_is_excluded(self):
        v = values([("2026-12-03", 13), ("2026-12-04", 6), ("2026-12-11", 5), ("2026-12-12", 7)])
        self.assertEqual(episodes(v), [])

    def test_new_episode_after_recovery(self):
        v = values([("2026-12-12", 7), ("2026-12-13", 12), ("2026-12-14", 9), ("2026-12-15", 8)])
        self.assertEqual(episodes(v), ["2026-12-14"])

    def test_boundary_ten_counts_as_not_fear(self):
        v = values([("2026-12-13", 10), ("2026-12-14", 9)])
        self.assertEqual(episodes(v), ["2026-12-14"])
        v = values([("2026-12-13", 9), ("2026-12-14", 9)])
        self.assertEqual(episodes(v), [])

    def test_missing_prior_day_gives_no_signal(self):
        self.assertEqual(episodes(values([("2026-12-14", 5)])), [])

    def test_conflicting_index_rows_rejected(self):
        with self.assertRaises(ValueError):
            index_by_day([{"timestamp": "1797120000", "value": "5"},
                          {"timestamp": "1797120000", "value": "6"}])

    def test_settlement_costs_and_funding_sign(self):
        r = settle(100.0, 110.0, [(1, 0.0001, 105.0)])
        qty = 100 / 100.05
        self.assertAlmostEqual(r["entryFill"], 100.05)
        self.assertAlmostEqual(r["exitFill"], 109.945)
        self.assertAlmostEqual(r["fees"], 0.0008 * qty * (100.05 + 109.945))
        self.assertAlmostEqual(r["fundingPaid"], 0.0001 * 105.0 * qty)  # positive rate debits longs
        self.assertAlmostEqual(r["net"], r["gross"] - r["fees"] - r["fundingPaid"])

    def test_lifecycle_and_missing_data_stays_pending(self):
        v = values([("2026-12-13", 12), ("2026-12-14", 9)])
        entry = at_four("2026-12-14")
        prices = {entry: 50000.0, at_four("2026-12-14", 7): 52000.0}
        open_at = prices.get
        cohorts = evaluate(v, entry - 1, open_at, lambda a, b: [])
        self.assertEqual({c["status"] for c in cohorts}, {"awaiting entry"})
        cohorts = evaluate(v, entry + HOUR, open_at, lambda a, b: [])
        self.assertEqual([c["status"] for c in cohorts], ["open", "open"])
        later = at_four("2026-12-14", 7) + HOUR
        cohorts = evaluate(v, later, open_at, lambda a, b: [])
        self.assertEqual([c["status"] for c in cohorts], ["closed", "open"])
        cohorts = evaluate(v, later, open_at, lambda a, b: None)
        self.assertEqual(cohorts[0]["status"], "pending data")  # never estimated


if __name__ == "__main__":
    unittest.main()

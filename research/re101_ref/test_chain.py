import unittest

from research.re101_ref.chain import extend


class ExtendTests(unittest.TestCase):
    def test_chains_new_daily_returns_from_old_endpoint(self):
        old = [("2026-01-01", 100.0), ("2026-01-02", 110.0)]
        new = [("2026-01-02", 55.0), ("2026-01-03", 60.5), ("2026-01-04", 50.0)]

        result = extend(old, new)

        self.assertEqual([day for day, _ in result], [day for day, _ in old + new[1:]])
        self.assertEqual(result[: len(old)], old)
        self.assertAlmostEqual(result[-2][1], 121.0)
        self.assertAlmostEqual(result[-1][1], 100.0)

    def test_does_not_modify_inputs_and_handles_overlap_only(self):
        old = [("2026-01-01", 100.0), ("2026-01-02", 110.0)]
        new = [("2026-01-02", 55.0)]
        old_before = old[:]
        new_before = new[:]

        self.assertEqual(extend(old, new), old)
        self.assertEqual(old, old_before)
        self.assertEqual(new, new_before)

    def test_requires_matching_overlap_day(self):
        with self.assertRaises(ValueError):
            extend([("2026-01-01", 100.0)], [("2026-01-02", 50.0)])

    def test_rejects_empty_malformed_nonpositive_or_nonmonotonic_series(self):
        valid = [("2026-01-01", 100.0)]
        invalid_pairs = [
            ([], valid),
            (valid, []),
            ([("2026-01-01", 0.0)], valid),
            (valid, [("2026-01-01", float("inf"))]),
            ([("2026-01-01", 10**400)], valid),
            ([("2026-01-01", 100.0), ("2026-01-01", 101.0)], valid),
            (valid, [("2026-01-01", 100.0), ("2025-12-31", 101.0)]),
            ([("2026-01-01",)], valid),
        ]

        for old, new in invalid_pairs:
            with self.subTest(old=old, new=new):
                with self.assertRaises(ValueError):
                    extend(old, new)

    def test_rejects_unrepresentable_chained_price(self):
        with self.assertRaises(ValueError):
            extend(
                [("2026-01-01", 1e308)],
                [("2026-01-01", 1.0), ("2026-01-02", 2.0)],
            )


if __name__ == "__main__":
    unittest.main()

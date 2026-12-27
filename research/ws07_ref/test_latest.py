import unittest

from research.ws07_ref import latest


class LatestTests(unittest.TestCase):
    def test_selects_latest_prior_publication_per_observation(self):
        rows = [
            ("2026-01-01", "2026-01-10", 11),
            ("2026-02-01", "2026-02-10", 20),
            ("2026-01-01", "2026-01-05", 10),
            ("2026-01-01", "2026-02-15", 12),
            ("2026-02-01", "2026-02-20", 21),
            ("2026-03-01", "2026-02-16", 30),
        ]
        original = rows[:]

        self.assertEqual(latest(rows, "2026-02-16"), {
            "2026-01-01": 12,
            "2026-02-01": 20,
        })
        self.assertEqual(rows, original)

    def test_release_becomes_available_the_following_day(self):
        rows = [
            ("2026-01-01", "2026-01-02", 1),
            ("2026-01-01", "2026-01-03", 2),
        ]
        self.assertEqual(latest(rows, "2026-01-02"), {})
        self.assertEqual(latest(rows, "2026-01-03"), {"2026-01-01": 1})
        self.assertEqual(latest(rows, "2026-01-04"), {"2026-01-01": 2})

    def test_empty_and_duplicate_publications(self):
        self.assertEqual(latest([], "2026-01-01"), {})
        rows = [
            ("2025-12-01", "2025-12-02", 1),
            ("2025-12-01", "2025-12-02", 0),
        ]
        self.assertEqual(latest(rows, "2026-01-01"), {"2025-12-01": 0})


if __name__ == "__main__":
    unittest.main()

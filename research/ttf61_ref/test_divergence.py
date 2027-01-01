import unittest

from divergence import RankingError, divergence, positive_alts, validate


def book(btc, alts_pos, n=100):
    """Synthetische Liste: BTC Rang 1, die ersten alts_pos Alts positiv."""
    e = [{"id": "bitcoin", "rank": 1, "change_7d": btc}]
    for k in range(2, n + 1):
        e.append({"id": f"c{k}", "rank": k, "change_7d": 1.0 if k - 2 < alts_pos else -1.0})
    return e


class T(unittest.TestCase):
    def test_signal(self):
        self.assertTrue(divergence(book(2, 60), book(2, 50)))

    def test_no_signal_cases(self):
        self.assertFalse(divergence(book(2, 50), book(2, 50)))  # gleich
        self.assertFalse(divergence(book(2, 50), book(2, 60)))  # steigt
        self.assertFalse(divergence(book(2, 60), book(-2, 50)))  # BTC negativ
        self.assertFalse(divergence(book(2, 60), book(0, 50)))  # BTC genau 0

    def test_zero_alt_not_positive(self):
        b = book(1, 5)
        b[2]["change_7d"] = 0.0
        self.assertEqual(positive_alts(validate(b)), 4)

    def test_tie(self):
        b = book(1, 5)
        b[5]["rank"] = 3
        with self.assertRaisesRegex(RankingError, "Gleichstand"):
            validate(b)

    def test_gap(self):
        b = book(1, 5)
        del b[10]
        with self.assertRaisesRegex(RankingError, "Luecken"):
            validate(b)

    def test_gap_via_out_of_range(self):
        b = book(1, 5)
        b[10]["rank"] = 101
        with self.assertRaises(RankingError):
            validate(b)

    def test_duplicate_id(self):
        b = book(1, 5)
        b[5]["id"] = "c2"
        with self.assertRaisesRegex(RankingError, "doppelte ID"):
            validate(b)

    def test_btc_not_first(self):
        b = book(1, 5)
        b[0]["rank"], b[1]["rank"] = 2, 1
        with self.assertRaisesRegex(RankingError, "Rang 1"):
            validate(b)

    def test_bad_values(self):
        for bad in (float("nan"), float("inf"), None, "1"):
            b = book(1, 5)
            b[3]["change_7d"] = bad
            with self.assertRaises(RankingError):
                validate(b)

    def test_id_sets_differ(self):
        b = book(2, 50)
        b[7]["id"] = "neu"
        with self.assertRaisesRegex(RankingError, "ID-Mengen"):
            divergence(book(2, 60), b)

    def test_reorder_ok(self):
        b = book(2, 50)
        b[2]["rank"], b[3]["rank"] = 4, 3
        self.assertTrue(divergence(book(2, 60), b))


if __name__ == "__main__":
    unittest.main()

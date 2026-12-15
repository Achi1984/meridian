import unittest

from btc_feed_reference import HOUR, closed_rows, match


class FeedReference(unittest.TestCase):
    def test_forming_bar_is_excluded_and_okx_shape_parsed(self):
        now = 10 * HOUR + 5
        okx = {"data": [[str(10 * HOUR), "1", "2", "0.5", "1.5", "9", "9", "9", "0"],
                        [str(9 * HOUR), "1", "2", "0.5", "1.4", "9", "9", "9", "1"]]}
        self.assertEqual(list(closed_rows("okx_swap", okx, now)), [9 * HOUR])
        binance = [[9 * HOUR, "1", "2", "0.5", "1.4", "9"]]
        self.assertEqual(closed_rows("binance_usdm", binance, now)[9 * HOUR], [1, 2, 0.5, 1.4])

    def test_match_counts_exact_equality(self):
        # Cubrik 13.12. 11:00Z row vs OKX swap, as observed on 2026-12-13.
        t = 1797159600000
        cubrik = {t: [47665.0, 47872.1, 47505.0, 47661.1]}
        ref = {"okx_swap": {t: [47667.7, 47877.9, 47526.5, 47660.1]},
               "same": {t: [47665.0, 47872.1, 47505.0, 47661.1]}}
        result = match(ref, cubrik)
        self.assertEqual(result["okx_swap"]["equal"], 0)
        self.assertEqual(result["same"]["equal"], 1)


if __name__ == "__main__":
    unittest.main()

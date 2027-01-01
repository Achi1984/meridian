import unittest

from scale import scale


class ScaleTests(unittest.TestCase):
    def test_pnl_and_occupancy_factors(self):
        for last_pnl, pnl_factor in ((None, 1), (-1, 0.5), (0, 1), (1, 1)):
            for occupied, occupied_factor in ((-1, 1), (0, 1), (1, 0.5), (3, 0.5)):
                with self.subTest(last_pnl=last_pnl, occupied=occupied):
                    self.assertEqual(
                        scale(last_pnl, occupied),
                        (pnl_factor, occupied_factor, pnl_factor * occupied_factor),
                    )


if __name__ == "__main__":
    unittest.main()

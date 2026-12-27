import math
import unittest

from research.gb26_ref.early import early


class EarlyTests(unittest.TestCase):
    def test_conditions_and_boundaries(self):
        baseline = dict(
            lo=100, hi=120, close=104, prev5=105, volume5=10, buy5=4, btc15=-1
        )
        cases = [
            ("baseline", {}, True),
            ("zero range", {"hi": 100}, False),
            ("reversed range", {"hi": 99}, False),
            ("below low", {"close": math.nextafter(100, -math.inf)}, False),
            ("at low", {"close": 100}, True),
            ("at quarter", {"close": 105, "prev5": 106}, True),
            ("above quarter", {"close": math.nextafter(105, math.inf), "prev5": 106}, False),
            ("unchanged five minute close", {"prev5": 104}, False),
            ("rising five minute close", {"prev5": 103}, False),
            ("zero volume", {"volume5": 0}, False),
            ("negative volume", {"volume5": -1}, False),
            ("equal buyer and seller volume", {"buy5": 5}, False),
            ("buyer majority", {"buy5": 6}, False),
            ("negative buy volume", {"buy5": -1}, True),
            ("flat bitcoin", {"btc15": 0}, True),
            ("rising bitcoin", {"btc15": math.nextafter(0, math.inf)}, False),
        ]
        for name, changes, expected in cases:
            with self.subTest(name=name):
                self.assertIs(early(**(baseline | changes)), expected)


if __name__ == "__main__":
    unittest.main()

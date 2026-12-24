import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import verify  # noqa: E402


class T(unittest.TestCase):
    def test_leer(self):
        r = verify([])
        self.assertEqual(r, {"net": 0.0, "ex5": 0.0, "share": None, "t": None})

    def test_fast_konstant(self):
        from datetime import date, timedelta
        rows = [{"day": (date(2021, 11, 29) + timedelta(days=7 * i)).isoformat(), "net": 1}
                for i in range(1, 261)]  # Woche 261 beginnt nach dem Fenster (Nullwoche)
        rows.append({"day": "2021-12-01", "net": 1})
        r = verify(rows)
        self.assertEqual(r["net"], 261.0)
        self.assertIsNotNone(r["t"])
        self.assertEqual(r["share"], 5 / 261)
        self.assertEqual(r["ex5"], 256.0)

    def test_fenster(self):
        rows = [{"day": "2021-11-30", "net": 100}, {"day": "2021-12-01", "net": 1},
                {"day": "2026-11-25", "net": 2}, {"day": "2026-11-26", "net": 100}]
        self.assertEqual(verify(rows)["net"], 3.0)

    def test_wochen_zusammenfassen_und_top5(self):
        rows = [{"day": "2021-12-01", "net": 3}, {"day": "2021-12-02", "net": 3},
                {"day": "2021-12-08", "net": 5}, {"day": "2021-12-15", "net": 4},
                {"day": "2021-12-22", "net": 3}, {"day": "2021-12-29", "net": 2},
                {"day": "2022-01-05", "net": 1}, {"day": "2022-01-12", "net": -4}]
        r = verify(rows)
        self.assertEqual(r["net"], 17.0)
        self.assertEqual(r["ex5"], 17.0 - 20.0)
        self.assertAlmostEqual(r["share"], 20 / 21)

    def test_nur_negativ(self):
        r = verify([{"day": "2022-01-05", "net": -2}])
        self.assertIsNone(r["share"])
        self.assertEqual(r["ex5"], -2.0)
        self.assertLess(r["t"], 0)

    def test_t_wert(self):
        r = verify([{"day": "2021-12-01", "net": 262}])
        mean = 1.0
        sd = math.sqrt((261 * 1 + 261**2) / 261)
        self.assertAlmostEqual(r["t"], mean / sd * math.sqrt(262))

    def test_ungueltig(self):
        for bad in [None, "x", [1], [{"day": "2022-1-1", "net": 1}],
                    [{"day": "2022-02-30", "net": 1}], [{"day": "2022-01-01"}],
                    [{"day": "2022-01-01", "net": float("nan")}],
                    [{"day": "2022-01-01", "net": float("inf")}],
                    [{"day": "2022-01-01", "net": True}],
                    [{"day": "2022-01-01", "net": "1"}],
                    [{"day": 20220101, "net": 1}], ["2022-01-01"],
                    [{"day": "2030-02-30", "net": 1}]]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                verify(bad)


if __name__ == "__main__":
    unittest.main()

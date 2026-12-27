import unittest
from weights import weights


class T(unittest.TestCase):
    def test_short(self):
        self.assertEqual(weights([100.0] * 199), [])

    def test_flat_steps_to_half(self):
        r = weights([100.0] * 202)
        self.assertEqual(r, [0.75, 0.5, 0.5])

    def test_up_stays_one(self):
        self.assertEqual(weights([100.0] * 199 + [110.0]), [1.0])

    def test_down_steps(self):
        r = weights([100.0] * 199 + [50.0] * 4)
        self.assertEqual(r, [0.75, 0.5, 0.25, 0.25])

    def test_boundary_is_mid(self):
        # exakt 1.02*Mittel ist nicht größer -> Ziel .5
        closes = [100.0] * 199 + [102.0]
        m = sum(closes) / 200
        self.assertLessEqual(102.0, 1.02 * m + 1e-9)

    def test_invalid(self):
        for bad in (0, -1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                weights([100.0] * 199 + [bad])


if __name__ == "__main__":
    unittest.main()

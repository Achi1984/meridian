import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from saver import metrics  # noqa: E402


class SaverTest(unittest.TestCase):
    def test_ohne_einzahlung(self):
        p, i, dd = metrics([1100, 990], [0, 0])
        self.assertAlmostEqual(p, -10)
        self.assertAlmostEqual(i, 990)
        self.assertAlmostEqual(dd, 10)

    def test_einzahlung_nicht_als_gewinn(self):
        p, i, dd = metrics([1000, 2000], [0, 1000])
        self.assertAlmostEqual(p, 0)
        self.assertAlmostEqual(i, 1000)
        self.assertAlmostEqual(dd, 0)

    def test_einzahlung_am_ersten_tag(self):
        p, i, dd = metrics([2200], [1000])
        self.assertAlmostEqual(p, 200)
        self.assertAlmostEqual(i, 1100)
        self.assertEqual(dd, 0)

    def test_drawdown_inkl_start(self):
        _, i, dd = metrics([900, 950], [0, 0])
        self.assertAlmostEqual(dd, 10)
        self.assertAlmostEqual(i, 950)

    def test_drawdown_vom_peak(self):
        _, _, dd = metrics([1200, 600, 900], [0, 0, 0])
        self.assertAlmostEqual(dd, 50)

    def test_ungueltig(self):
        for v, d in [([], []), ([1], [0, 0]), ([0], [0]), ([1], [-1]), ([float("nan")], [0])]:
            with self.assertRaises(ValueError):
                metrics(v, d)


if __name__ == "__main__":
    unittest.main()

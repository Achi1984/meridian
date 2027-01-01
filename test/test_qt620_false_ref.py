from pathlib import Path
import math
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/qt620-claude"))
from false_ref import failed

H = [10.0] * 19 + [12.0]


class FalseRefTest(unittest.TestCase):
    def test_fehlausbruch(self):
        self.assertTrue(failed(H, 13, 12))
        self.assertTrue(failed(H, 13, 11))

    def test_gueltiger_ausbruch(self):
        self.assertFalse(failed(H, 13, 12.01))

    def test_kein_neues_hoch(self):
        self.assertFalse(failed(H, 12, 11))
        self.assertFalse(failed(H, 11, 10))

    def test_ungueltig(self):
        for bad in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                failed(H, bad, 11)
            with self.assertRaises(ValueError):
                failed(H, 13, bad)
            with self.assertRaises(ValueError):
                failed([bad] + H[1:], 13, 11)
        with self.assertRaises(ValueError):
            failed(H[:19], 13, 11)
        with self.assertRaises(TypeError):
            failed(H, "13", 11)
        with self.assertRaises(TypeError):
            failed(H, True, 11)


if __name__ == "__main__":
    unittest.main()

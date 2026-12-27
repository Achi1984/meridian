import math
import unittest

from claude141 import block


class VetoTest(unittest.TestCase):
    def test_missing_or_nonfinite(self):
        for a, b in [(None, 0.0), (0.0, None), (math.nan, 0.0), (0.0, math.inf), (-math.inf, 0.0)]:
            self.assertTrue(block(a, b))

    def test_block(self):
        self.assertTrue(block(-0.02, -0.01))
        self.assertTrue(block(-0.01, 0.02))

    def test_pass(self):
        self.assertFalse(block(-0.01, -0.02))
        self.assertFalse(block(-0.01, -0.01))
        self.assertFalse(block(0.0, 0.01))
        self.assertFalse(block(0.02, -0.05))


if __name__ == "__main__":
    unittest.main()

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reference import veto  # noqa: E402


class VetoTest(unittest.TestCase):
    def test_keine_bedingung(self):
        self.assertIs(veto(-1, -0.1, 0.2), False)

    def test_eine_bedingung(self):
        self.assertIs(veto(1, -0.1, 0.2), False)
        self.assertIs(veto(-1, 0.1, 0.2), False)
        self.assertIs(veto(-1, -0.1, 0.9), False)

    def test_zwei_bedingungen(self):
        self.assertIs(veto(1, 0.1, 0.2), True)
        self.assertIs(veto(1, -0.1, 0.9), True)
        self.assertIs(veto(-1, 0.1, 0.9), True)

    def test_drei_bedingungen(self):
        self.assertIs(veto(1, 0.1, 0.9), True)

    def test_grenzen_strikt(self):
        self.assertIs(veto(0, 0, 0.55), False)
        self.assertIs(veto(0, 0.1, 0.55), False)
        self.assertIs(veto(0, 0.1, 0.56), True)

    def test_fehlende_werte(self):
        self.assertIsNone(veto(None, 0.1, 0.9))
        self.assertIsNone(veto(1, None, 0.9))
        self.assertIsNone(veto(1, 0.1, None))


if __name__ == "__main__":
    unittest.main()

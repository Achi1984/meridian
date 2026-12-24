import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import veto  # noqa: E402

NAN = float("nan")
INF = float("inf")


class VetoTest(unittest.TestCase):
    def test_alle_vier(self):
        self.assertIs(veto(1, 2, 1, 1, -0.1), True)

    def test_genau_drei_je_kriterium_fehlt(self):
        self.assertIs(veto(-1, 2, 1, 1, -0.1), True)
        self.assertIs(veto(1, 1.5, 2, 1, -0.1), True)
        self.assertIs(veto(1, 2, 1, -1, -0.1), True)
        self.assertIs(veto(1, 2, 1, 1, 0.1), True)

    def test_zwei_reichen_nicht(self):
        self.assertIs(veto(1, 2, 1, -1, 0.1), False)
        self.assertIs(veto(-1, 1, 2, 1, -0.1), False)

    def test_keines(self):
        self.assertIs(veto(-1, 1, 2, -1, 0.1), False)

    def test_grenzen_strikt(self):
        # change=0, volume==average, oi=0, funding=0 erfüllen nichts
        self.assertIs(veto(0, 1, 1, 0, 0), False)
        # drei erfüllt, vierte genau an der Grenze
        self.assertIs(veto(0, 2, 1, 1, -0.1), True)
        self.assertIs(veto(1, 1, 1, 1, -0.1), True)
        self.assertIs(veto(1, 2, 1, 0, -0.1), True)
        self.assertIs(veto(1, 2, 1, 1, 0), True)
        # zwei erfüllt, zwei genau an der Grenze
        self.assertIs(veto(0, 1, 1, 1, -0.1), False)

    def test_fehlend(self):
        for pos in range(5):
            args = [1, 2, 1, 1, -0.1]
            args[pos] = None
            self.assertIsNone(veto(*args))

    def test_nicht_endlich(self):
        for bad in (NAN, INF, -INF):
            for pos in range(5):
                args = [1, 2, 1, 1, -0.1]
                args[pos] = bad
                self.assertIsNone(veto(*args))

    def test_ungueltige_typen(self):
        self.assertIsNone(veto("1", 2, 1, 1, -0.1))
        self.assertIsNone(veto(True, 2, 1, 1, -0.1))

    def test_rueckgabe_ist_bool(self):
        self.assertIsInstance(veto(1, 2, 1, 1, -0.1), bool)


if __name__ == "__main__":
    unittest.main()

import unittest

from time_ref import DAY_MS, audit


class AuditTest(unittest.TestCase):
    def test_basis(self):
        rows = [(0, 1.0), (DAY_MS - 1, -0.5), (DAY_MS, 2.0), (2 * DAY_MS, -1.0)]
        # Tage: 0.5, 2.0, -1.0 -> 3 Tage, 2 positiv, ohne besten: -0.5
        # sortiert, Index ab 2: 2.0 + -1.0 = 1.0
        self.assertEqual(audit(rows), (3, 2, -0.5, 1.0))

    def test_tagesgrenze_utc(self):
        self.assertEqual(audit([(DAY_MS - 1, 1.0), (DAY_MS, 1.0)])[0], 2)

    def test_unsortiert_und_stabil(self):
        rows = [(DAY_MS, 3.0), (0, 1.0), (0, 2.0)]
        # sortiert: (0,1),(0,2),(DAY,3); Index ab 1: 2+3
        self.assertEqual(audit(rows)[3], 5.0)

    def test_einzeln(self):
        self.assertEqual(audit([(5, 1.5)]), (1, 1, 0.0, 1.5))

    def test_negativer_tag_zero_nicht_positiv(self):
        self.assertEqual(audit([(0, 1.0), (1, -1.0)])[1], 0)

    def test_vor_1970(self):
        self.assertEqual(audit([(-1, 1.0), (0, 1.0)])[0], 2)

    def test_fehler(self):
        for bad in ([], [(0, float("nan"))], [(0, float("inf"))], [(0.5, 1.0)]):
            with self.assertRaises(ValueError):
                audit(bad)


if __name__ == "__main__":
    unittest.main()

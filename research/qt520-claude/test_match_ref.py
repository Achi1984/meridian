import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from match_ref import match  # noqa: E402


class MatchTest(unittest.TestCase):
    def test_leer(self):
        self.assertIsNone(match("2026-01-01", 0.1, []))

    def test_nur_gleicher_tag(self):
        self.assertIsNone(match("2026-01-01", 0.1, [("2026-01-01T10:00:00", 0.1)]))

    def test_naechster(self):
        losses = [("2026-01-02T01:00", 0.30), ("2026-01-03T01:00", 0.12)]
        self.assertEqual(match("2026-01-01", 0.1, losses), "2026-01-03T01:00")

    def test_gleichstand_lexikografisch(self):
        losses = [("2026-01-05T00:00", 0.2), ("2026-01-02T09:00", 0.0)]
        self.assertEqual(match("2026-01-01", 0.1, losses), "2026-01-02T09:00")

    def test_gleicher_tag_ignoriert(self):
        losses = [("2026-01-01T05:00", 0.1), ("2026-01-02T05:00", 0.5)]
        self.assertEqual(match("2026-01-01", 0.1, losses), "2026-01-02T05:00")


if __name__ == "__main__":
    unittest.main()

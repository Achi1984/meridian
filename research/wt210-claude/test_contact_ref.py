import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contact_ref import contact  # noqa: E402


class ContactTest(unittest.TestCase):
    def test_none(self):
        self.assertIsNone(contact(100, 1, [(0, 100), (5000, 99), (9000, 101)]))
        self.assertIsNone(contact(100, 1, []))

    def test_long_sl_equal_and_follow(self):
        pr = [(0, 100), (10, 98.5), (500, 90), (1010, 95), (2000, 96)]
        self.assertEqual(contact(100, 1, pr), (1, "sl", 3))

    def test_follow_exactly_1000(self):
        pr = [(0, 102.5), (999, 1), (1000, 2)]
        self.assertEqual(contact(100, 1, pr), (0, "tp", 2))

    def test_short(self):
        self.assertEqual(contact(200, -1, [(0, 201), (1, 203), (2000, 1)]), (1, "sl", 2))
        self.assertEqual(contact(200, -1, [(0, 195), (1, 205)]), (0, "tp", None))

    def test_first_contact_wins(self):
        self.assertEqual(contact(100, 1, [(0, 103), (1, 90), (1000, 50)])[:2], (0, "tp"))

    def test_float_boundary(self):
        self.assertEqual(contact(0.3, 1, [(0, 0.2955)])[:2], (0, "sl"))
        self.assertEqual(contact(1.1, -1, [(0, 1.1165)])[:2], (0, "sl"))

    def test_no_follow(self):
        self.assertEqual(contact(100, 1, [(0, 98), (999, 98)]), (0, "sl", None))


if __name__ == "__main__":
    unittest.main()

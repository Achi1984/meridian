import unittest
from replay import conflicts, change, run


class Restart(unittest.TestCase):
    def setUp(self):
        rows = [(i, 1, 1440) for i in range(229)]
        self.a, self.b = rows[:-1], rows[1:]

    def test_new_price(self):
        self.assertEqual(conflicts(self.a, change(self.b, -1)), [])

    def test_ends(self):
        for i in (0, 226):
            self.assertEqual(conflicts(self.a, change(self.b, i)), [i+1])

    def test_multiple(self):
        self.assertEqual(conflicts(self.a, change(change(self.b, 0), 2)), [1, 3])

    def test_gap(self):
        with self.assertRaises(ValueError):
            conflicts(self.a, self.b[1:])

    def test_pinned_behavior(self):
        self.assertEqual(run()['persisted_despite_revision'], 227)

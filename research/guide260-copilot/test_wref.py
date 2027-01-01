import unittest

from wref import block


class WarningWindowTests(unittest.TestCase):
    def test_boundaries_for_both_sides(self):
        start = 1704067200
        for side in (-1, 1):
            for offset, expected in ((1199, False), (1200, True),
                                     (4799, True), (4800, False)):
                with self.subTest(side=side, offset=offset):
                    self.assertEqual(block(start + offset, side, [(start, -side)]),
                                     expected)

    def test_same_direction_and_empty_events_do_not_block(self):
        for side in (-1, 1):
            self.assertFalse(block(1200, side, []))
            self.assertFalse(block(1200, side, [(0, side)]))

    def test_any_opposite_event_can_block(self):
        events = [(3600, -1), (0, 1), (0, -1)]
        self.assertTrue(block(1200, 1, events))
        self.assertTrue(block(4800, 1, events))
        self.assertFalse(block(8400, 1, events))


if __name__ == '__main__':
    unittest.main()

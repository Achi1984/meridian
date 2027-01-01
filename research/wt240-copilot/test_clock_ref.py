import unittest

from clock_ref import clock


class ClockTests(unittest.TestCase):
    def test_same_slot_returns_start_and_floored_event_seconds(self):
        self.assertEqual(clock(1_799_999, 900_001), (900_000, 1_799))

    def test_exact_slot_boundary_belongs_to_new_slot(self):
        self.assertEqual(clock(900_000, 900_000), (900_000, 900))

    def test_different_slots_return_none(self):
        self.assertIsNone(clock(899_999, 900_000))


if __name__ == "__main__":
    unittest.main()

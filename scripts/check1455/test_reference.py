import unittest

from reference import exit_now


class ExitNowTest(unittest.TestCase):
    def call(self, age, entry=100, last=105, hour_ago=100, peak=110, trailing=False):
        return exit_now(age, entry, last, hour_ago, peak, trailing)

    def test_checkpoints_exit_when_not_above_entry(self):
        for age in (16, 32):
            self.assertTrue(self.call(age, entry=105, last=105, hour_ago=100))
            self.assertTrue(self.call(age, entry=106, last=105, hour_ago=100))

    def test_checkpoints_exit_when_not_above_hour_ago(self):
        for age in (16, 32):
            self.assertTrue(self.call(age, hour_ago=105))
            self.assertTrue(self.call(age, hour_ago=106))

    def test_checkpoints_hold_when_above_both(self):
        for age in (16, 32):
            self.assertFalse(self.call(age))

    def test_other_ages_ignore_entry_and_hour_ago(self):
        for age in (17, 31, 33, 63):
            self.assertFalse(self.call(age, entry=200, hour_ago=200))

    def test_age_64_always_exits(self):
        self.assertTrue(self.call(64))
        self.assertTrue(self.call(64, trailing=True, peak=100))

    def test_trailing_from_age_32(self):
        self.assertTrue(self.call(32, last=98, entry=90, hour_ago=90, peak=100, trailing=True))
        self.assertTrue(self.call(40, last=97, peak=100, trailing=True))
        self.assertFalse(self.call(40, last=98.01, peak=100, trailing=True))
        self.assertFalse(self.call(40, last=90, peak=100, trailing=False))

    def test_trailing_not_before_age_32(self):
        self.assertFalse(self.call(31, last=90, peak=100, trailing=True))
        self.assertFalse(self.call(17, last=90, peak=100, trailing=True))

    def test_range_validation(self):
        for age in (15, 65, 0, -1):
            with self.assertRaises(ValueError):
                self.call(age)
        for age in (16.0, 20.5, "16", None, True):
            with self.assertRaises(ValueError):
                self.call(age)


if __name__ == "__main__":
    unittest.main()

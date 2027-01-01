import unittest

from trigger_ref import trigger


class TriggerTest(unittest.TestCase):
    def setUp(self):
        self.prior96 = [3, 1] * 48
        self.values = dict(
            hour_open=100,
            bar_open=98,
            low=98,
            close=1.005 * 98,
            volume=3,
            prior96=self.prior96,
        )

    def test_inclusive_boundaries_and_median(self):
        self.assertIs(trigger(**self.values), True)
        self.assertEqual(self.prior96, [3, 1] * 48)

    def test_each_condition_is_required(self):
        for field, value in (
            ("hour_open", 99.9999),
            ("bar_open", self.values["close"]),
            ("close", 1.005 * 98 - 0.0001),
            ("volume", 2.9999),
        ):
            with self.subTest(field=field):
                values = {**self.values, field: value}
                self.assertIs(trigger(**values), False)

    def test_volume_uses_median_not_mean(self):
        self.values["prior96"] = [1] * 95 + [1000]
        self.values["volume"] = 1.5
        self.assertIs(trigger(**self.values), True)


if __name__ == "__main__":
    unittest.main()

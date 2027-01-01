import unittest

from weekly_factor import factor


class WeeklyFactorTests(unittest.TestCase):
    def test_all_boolean_combinations(self):
        cases = (
            (False, False, False, 1.0),
            (False, False, True, 0.5),
            (True, False, False, 0.5),
            (True, False, True, 0.25),
            (False, True, False, 0.0),
            (False, True, True, 0.0),
            (True, True, False, 0.0),
            (True, True, True, 0.0),
        )
        for hot, bear, loss, expected in cases:
            with self.subTest(hot=hot, bear=bear, loss=loss):
                self.assertEqual(factor(hot, bear, loss), expected)

    def test_invalid_inputs_are_rejected_even_when_bear_is_true(self):
        for invalid in (None, 0, 1, 0.0, 1.0, "", "true", [], object()):
            for index in range(3):
                for bear in (False, True):
                    arguments = [False, bear, False]
                    arguments[index] = invalid
                    with self.subTest(invalid=invalid, index=index, bear=bear):
                        with self.assertRaises(TypeError):
                            factor(*arguments)


if __name__ == "__main__":
    unittest.main()

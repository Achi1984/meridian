import unittest

from passive_ref import passive


class PassiveTest(unittest.TestCase):
    def test_long_rounds_down_and_requires_strict_trade_through(self):
        for side in (1, 'long'):
            with self.subTest(side=side):
                self.assertEqual(passive(side, '100', '99.959', '101', '0.03'), 99.96)
                self.assertIsNone(passive(side, '100', '99.96', '101', '0.03'))
                self.assertIsNone(passive(side, '100', '99.97', '101', '0.03'))

    def test_short_rounds_up_and_requires_strict_trade_through(self):
        for side in (-1, 'short'):
            with self.subTest(side=side):
                self.assertEqual(passive(side, '100', '99', '100.031', '0.07'), 100.03)
                self.assertIsNone(passive(side, '100', '99', '100.03', '0.07'))
                self.assertIsNone(passive(side, '100', '99', '100.02', '0.07'))

    def test_exact_tick_and_float_inputs(self):
        self.assertEqual(passive(1, 100.0, 99.97, 101, 0.01), 99.98)
        self.assertEqual(passive(-1, 100.0, 99, 100.03, 0.01), 100.02)
        self.assertEqual(passive(1, 0.3, 0.29993, 0.31, 0.00001), 0.29994)
        self.assertEqual(passive(-1, 0.3, 0.29, 0.30007, 0.00001), 0.30006)

    def test_invalid_side_and_tick(self):
        with self.assertRaises(ValueError):
            passive('other', 100, 99, 101, 0.01)
        for tick in (0, -0.01, 'NaN', 'Infinity'):
            with self.subTest(tick=tick), self.assertRaises(ValueError):
                passive(1, 100, 99, 101, tick)


if __name__ == '__main__':
    unittest.main()

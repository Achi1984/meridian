import unittest
from datetime import date, timedelta
from run94 import build
from replay91 import decide


def series(n, first='2024-01-01', price=100.):
    f = date.fromisoformat(first)
    return {str(f + timedelta(days=i)): [price, 1000., [[price] * 4] * 24] for i in range(n)}


class BuildTest(unittest.TestCase):
    def test_layout_and_side(self):
        x = build(series(36), 'A', '2024-01-01', 30, ''); self.assertEqual((x['day'], len(x['bars']), len(x['daily'])), ('2024-01-31', 121, 30))
        self.assertEqual(decide(x, {('A', '2024-01-01'): 'crypto'})[:2], ('signal', -1))

    def test_no_later_data_in_the_decision(self):
        s = series(36); s['2024-01-31'] = [500., 9e9, [[500.] * 4] * 24]
        self.assertNotIn('2024-01-31', build(s, 'A', '2024-01-01', 30, '')['daily'])

    def test_missing_files(self):
        s = series(36); del s['2024-01-20']
        self.assertEqual(decide(build(s, 'A', '2024-01-01', 30, ''), {('A', '2024-01-01'): 'crypto'})[0], 'missing_price')
        s = series(33); self.assertIsNone(build(s, 'A', '2024-01-01', 30, '')['bars'][80])

    def test_quiet_hours_carry_the_last_price(self):
        s = series(36); s['2024-01-31'][2] = [None, [100., 101., 99., 101.]] + [None] * 22
        s['2024-01-30'][2] = [[90.] * 4] + [None] * 23
        s['2024-02-05'] = [777., 1000., [None] * 10 + [[777.] * 4] * 14]
        b = build(s, 'A', '2024-01-01', 30, '')['bars']; self.assertEqual((b[0], b[2]), ([90.] * 4, [101.] * 4)); self.assertEqual(b[120], [100.] * 4)


if __name__ == '__main__':
    unittest.main()

import unittest
from paired55 import calendar, compare, intervals


def sample():
    return [dict(basket=b, week=w, pause7=i, extend7=i+1, trail7=i-2)
            for b in ('old', 'new') for i, w in enumerate(calendar())]


class PairedTest(unittest.TestCase):
    def test_constant_pairing(self):
        rows = compare(reversed(sample()))
        self.assertEqual(len(rows), 4)
        for r in rows:
            expected = 206 if r['rule'] == 'extend7' else -412
            self.assertEqual([r[k] for k in ('delta', 'p05', 'p95')], [expected]*3)
            self.assertEqual(sum(r[f'delta_{y}'] for y in range(2023, 2027)), expected)

    def test_calendar(self):
        weeks = list(calendar())
        self.assertEqual((len(weeks), weeks[0], weeks[-1]), (206, '2022-52', '2026-49'))
        rows = sample()
        for case in (rows[:-1], rows + rows[:1], rows[:-1]+[dict(rows[-1], week='2026-50')],
                     rows[:-1]+[dict(rows[-1], week='2027-01')],
                     rows[:-1]+[dict(rows[-1], pause7='nan')]):
            with self.assertRaises(ValueError):
                compare(case)

    def test_single_circular_block(self):
        self.assertEqual(intervals([1, 3, 5, 11]), (20, 20))

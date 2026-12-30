"""Independent integer cash-flow and exhaustive peak/trough checks for #3176."""
from fractions import Fraction
from itertools import accumulate
from random import Random
import unittest

from week_pairs import compare


def cashflows(rows):
    normal, stressed = [], []
    for _, gross, fee, slippage, funding, _ in rows:
        normal.append(gross + funding - fee - slippage)
        stressed.append(normal[-1] - fee - slippage)
    return normal, stressed


def closing_and_drawdown(flows, omitted):
    balances = list(accumulate((v for i, v in enumerate(flows) if i not in omitted),
                               initial=100000))
    # Enumerate every ordered pair of balances, including the opening balance.
    loss = max(Fraction(start - end, start)
               for i, start in enumerate(balances) for end in balances[i:])
    return balances[-1], loss


class WeekPairsReference(unittest.TestCase):
    def test_100_seeded_twelve_week_comparisons(self):
        rng = Random(3176)

        def series():
            return [(week, rng.randint(-350, 850), rng.randint(0, 60),
                     rng.randint(0, 50), rng.randint(-30, 30), 500)
                    for week in range(12)]

        for case in range(100):
            control, candidate = series(), series()
            old, new = cashflows(control), cashflows(candidate)
            differences = [b - a for a, b in zip(old[0], new[0])]
            removed = set()
            for _ in range(5):
                best = max(differences)
                if best <= 0:
                    break
                first = differences.index(best)
                removed.add(first)
                differences[first] = 0

            actual = compare(control, candidate)
            for name, cost, omitted in (('base', 0, ()), ('double', 1, ()),
                                        ('trimmed', 0, removed), ('combined', 1, removed)):
                with self.subTest(case=case, scenario=name):
                    left, left_dd = closing_and_drawdown(old[cost], omitted)
                    right, right_dd = closing_and_drawdown(new[cost], omitted)
                    row = actual[name]
                    self.assertEqual(row['delta'], right - left)
                    self.assertAlmostEqual(float(row['control_dd']), float(left_dd), places=12)
                    self.assertAlmostEqual(float(row['candidate_dd']), float(right_dd), places=12)

    def test_tied_earliest_win_stays_removed_when_costs_double(self):
        control = [(i, 0, 0, 0, 0, 500) for i in range(12)]
        candidate = [(i, 100 if i < 6 else 0, 0, 0, 0, 500) for i in range(12)]
        candidate[0] = (0, 300, 75, 125, 0, 500)
        result = compare(control, candidate)
        self.assertEqual(result['base']['delta'], 600)
        self.assertEqual(result['double']['delta'], 400)
        self.assertAlmostEqual(float(result['double']['candidate_dd']), 0.001, places=12)
        for name in ('trimmed', 'combined'):
            self.assertEqual(result[name]['delta'], 100)
            self.assertEqual(result[name]['candidate_dd'], 0)

    def test_only_positive_excess_removed_even_when_both_lose(self):
        control = [(i, -200, 0, 0, 0, 500) for i in range(12)]
        candidate = [(i, -200, 0, 0, -10, 500) for i in range(12)]
        candidate[0] = (0, -200, 0, 0, 10, 500)
        candidate[1] = (1, -200, 0, 0, 0, 500)
        result = compare(control, candidate)
        for name in ('trimmed', 'combined'):
            self.assertEqual(result[name]['delta'], -100)
            self.assertAlmostEqual(float(result[name]['control_dd']), 0.022, places=12)
            self.assertAlmostEqual(float(result[name]['candidate_dd']), 0.023, places=12)

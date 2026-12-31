import random
import unittest
from common_minutes import MIN, common_minutes

DAY = 1440
# 2027-01-01 00:00 UTC ist ein Freitag; der 02./03.01. ist Wochenende.
FRI = 1798761600000


def reference(arms, begin, end):
    """Unabhängig: Minute für Minute als Bitliste, Serien per String-Zerlegung."""
    n = (end - begin) // MIN
    bits = ''.join('1' if all(begin + i * MIN in set(v) for v in arms.values()) else '0'
                   for i in range(n))
    runs = [len(r) for r in bits.split('1')]
    return bits.count('1'), max(runs)


class Fixed(unittest.TestCase):
    def arms(self, a, b, c, base=0):
        return {k: [base + i * MIN for i in v] for k, v in zip('ABC', (a, b, c))}

    def test_basic(self):
        r = common_minutes(self.arms(range(10), [0, 1, 2, 3, 5, 6, 7, 8, 9], range(10)), 0, 10 * MIN)
        self.assertEqual((r['common'], r['missing'], r['longest_gap']), (9, 1, 1))

    def test_any_arm_missing_chains_gap(self):
        # A fehlt bei 2,3; B bei 3,4; C bei 5: gemeinsame Serie 2..5 = 4
        r = common_minutes(self.arms([0, 1, 4, 5, 6, 7], [0, 1, 2, 5, 6, 7], [0, 1, 2, 3, 4, 6, 7]), 0, 8 * MIN)
        self.assertEqual((r['common'], r['longest_gap']), (4, 4))

    def test_edges_and_half_open(self):
        full = range(3, 7)
        r = common_minutes(self.arms(full, full, full), 0, 10 * MIN)
        self.assertEqual((r['common'], r['longest_gap']), (4, 3))  # Rand hinten 7,8,9
        # Minute `end` liegt außerhalb und zählt nicht
        r = common_minutes(self.arms([0, 1, 2], [0, 1, 2], [0, 1, 2]), 0, 2 * MIN)
        self.assertEqual((r['common'], r['missing'], r['longest_gap']), (2, 0, 0))

    def test_empty_arm_and_duplicates(self):
        r = common_minutes(self.arms([0, 0, 1], [0, 1], []), 0, 3 * MIN)
        self.assertEqual((r['common'], r['longest_gap']), (0, 3))
        self.assertEqual(r['per_arm'], {'A': 2, 'B': 2, 'C': 0})

    def test_weekend(self):
        begin, end = FRI, FRI + 4 * DAY * MIN  # Fr–Mo
        def arm(skip_weekend):
            return [begin + i * MIN for i in range(4 * DAY)
                    if not (skip_weekend and DAY <= i < 3 * DAY)]
        r = common_minutes(dict(A=arm(True), B=arm(True), C=arm(False)), begin, end)
        self.assertEqual((r['common'], r['longest_gap']), (2 * DAY, 2 * DAY))
        # Wochenende nur bei einem Arm leer bleibt trotzdem gemeinsame Lücke
        r = common_minutes(dict(A=arm(True), B=arm(False), C=arm(False)), begin, end)
        self.assertEqual(r['longest_gap'], 2 * DAY)

    def test_invalid(self):
        for args in (({'A': [1]}, 0, MIN), ({'A': [0]}, MIN, MIN), ({'A': [0]}, 0, 5), ({}, 0, MIN)):
            with self.assertRaises(ValueError):
                common_minutes(*args)


class Randomised(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(155)
        for _ in range(300):
            n = rng.randint(1, 60)
            begin = rng.randint(0, 5) * MIN
            end = begin + n * MIN
            p = rng.choice((0.1, 0.5, 0.9, 1.0))
            arms = {k: [begin + (i - 3) * MIN for i in range(n + 6) if rng.random() < p]
                    for k in 'ABC'}
            common, longest = reference(arms, begin, end)
            r = common_minutes(arms, begin, end)
            self.assertEqual((r['common'], r['longest_gap']), (common, longest), (arms, begin, end))
            self.assertEqual(r['common'] + r['missing'], r['expected'])


if __name__ == '__main__':
    unittest.main()

"""Referenz für die Value Area (M19.157).

area(weights) -> (poc, lo, hi), nullbasierte Indizes, hi inklusive.
Start am ersten Maximum (POC). Dann wird jeweils das größere unmittelbar
angrenzende Einzelintervall ergänzt, bei Gleichstand das untere, bis die
Summe mindestens 70 % der Gesamtmasse erreicht.
"""
import math
import unittest

SHARE_NUM, SHARE_DEN = 7, 10


def area(weights):
    w = list(weights)
    if not w:
        raise ValueError("weights is empty")
    for x in w:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise TypeError("weights must be numbers")
        if not math.isfinite(x) or x < 0:
            raise ValueError("weights must be finite and non-negative")
    total = sum(w)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("total mass must be positive and finite")
    poc = w.index(max(w))
    lo = hi = poc
    acc = w[poc]
    while acc * SHARE_DEN < total * SHARE_NUM:
        below = w[lo - 1] if lo > 0 else None
        above = w[hi + 1] if hi < len(w) - 1 else None
        if below is None and above is None:
            break  # nur durch Rundung möglich
        if above is None or (below is not None and below >= above):
            lo -= 1
            acc += below
        else:
            hi += 1
            acc += above
    return poc, lo, hi


class AreaTest(unittest.TestCase):
    def test_single(self):
        self.assertEqual(area([5]), (0, 0, 0))

    def test_poc_alone_enough(self):
        self.assertEqual(area([1, 8, 1]), (1, 1, 1))

    def test_first_maximum(self):
        self.assertEqual(area([3, 3, 3])[0], 0)
        self.assertEqual(area([1, 4, 4, 1])[0], 1)

    def test_tie_goes_down(self):
        # 2,5,2 -> 5 von 9 (55 %) nicht genug; Gleichstand: unten zuerst
        self.assertEqual(area([2, 5, 2]), (1, 0, 1))

    def test_larger_neighbour(self):
        self.assertEqual(area([1, 5, 3, 1]), (1, 1, 2))
        self.assertEqual(area([1, 3, 5, 1]), (2, 1, 2))

    def test_left_edge(self):
        self.assertEqual(area([6, 2, 1, 1]), (0, 0, 1))

    def test_right_edge(self):
        self.assertEqual(area([1, 1, 2, 6]), (3, 2, 3))

    def test_exact_threshold(self):
        # 7 von 10 genügt (>=)
        self.assertEqual(area([7, 3]), (0, 0, 0))
        self.assertEqual(area([3, 7]), (1, 1, 1))

    def test_just_below_threshold(self):
        self.assertEqual(area([69, 31]), (0, 0, 1))

    def test_zeros(self):
        self.assertEqual(area([0, 0, 5, 0, 0]), (2, 2, 2))
        self.assertEqual(area([0, 4, 0, 0, 4, 2]), (1, 0, 4))

    def test_all_intervals(self):
        self.assertEqual(area([1, 1, 1, 1]), (0, 0, 2))

    def test_floats(self):
        self.assertEqual(area([0.1, 0.2, 0.7]), (2, 2, 2))

    def test_errors(self):
        for bad in ([], [0], [0, 0], [1, -1], [1, float("nan")],
                    [1, float("inf")], [float("inf"), float("inf")]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                area(bad)
        for bad in ([1, "2"], [None], [True, 1]):
            with self.assertRaises(TypeError, msg=repr(bad)):
                area(bad)

    def test_input_not_mutated_and_iterable(self):
        data = [1, 5, 3, 1]
        area(data)
        self.assertEqual(data, [1, 5, 3, 1])
        self.assertEqual(area(iter(data)), (1, 1, 2))


if __name__ == "__main__":
    unittest.main()

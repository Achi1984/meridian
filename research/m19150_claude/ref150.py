"""Unabhängige Referenzprüfung der Signale A, B, C (M19.146-148).

Reine Funktion ohne Datenzugriff. Ungültige Eingaben lösen ValueError aus.
"""
import math
import unittest


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name}: keine Zahl")
    if not math.isfinite(x):
        raise ValueError(f"{name}: nicht endlich")
    return float(x)


def _returns(xs, name):
    try:
        xs = list(xs)
    except TypeError:
        raise ValueError(f"{name}: keine Liste") from None
    if len(xs) != 5:
        raise ValueError(f"{name}: genau 5 Renditen nötig")
    return [_num(x, name) for x in xs]


def flags(v0, b0, v1, b1, r, prev, now):
    """Liefert (A, B, C) als bool-Tupel."""
    v0, b0, v1, b1 = (_num(x, n) for x, n in ((v0, "v0"), (b0, "b0"), (v1, "v1"), (b1, "b1")))
    r = _num(r, "r")
    if v0 <= 0 or v1 <= 0:
        raise ValueError("Volumen muss > 0 sein")
    if not (0 <= b0 <= v0) or not (0 <= b1 <= v1):
        raise ValueError("Kaufmenge muss zwischen 0 und Volumen liegen")
    prev = _returns(prev, "prev")
    now = _returns(now, "now")

    share1 = b1 / v1
    share0 = b0 / v0
    a = r > 0 and share1 > 0.5
    b = r < 0 and share1 < 0.5 and share1 < share0
    pos_now = sum(1 for x in now if x > 0)
    pos_prev = sum(1 for x in prev if x > 0)
    c = pos_now >= 3 and pos_now > pos_prev
    return (a, b, c)


class FlagsTest(unittest.TestCase):
    P = [0.0] * 5
    N = [0.0] * 5

    def f(self, v0=10, b0=5, v1=10, b1=5, r=0.0, prev=None, now=None):
        return flags(v0, b0, v1, b1, r, prev or self.P, now or self.N)

    def test_a(self):
        self.assertEqual(self.f(b1=6, r=0.01)[0], True)
        self.assertEqual(self.f(b1=5, r=0.01)[0], False)  # genau 0,5
        self.assertEqual(self.f(b1=6, r=0.0)[0], False)  # r = 0
        self.assertEqual(self.f(b1=6, r=-0.01)[0], False)

    def test_b(self):
        self.assertEqual(self.f(b0=6, b1=4, r=-0.01)[1], True)
        self.assertEqual(self.f(b0=4, b1=4, r=-0.01)[1], False)  # nicht kleiner als vorher
        self.assertEqual(self.f(b0=6, b1=5, r=-0.01)[1], False)  # genau 0,5
        self.assertEqual(self.f(b0=6, b1=4, r=0.0)[1], False)
        self.assertEqual(self.f(b0=6, b1=4, r=0.01)[1], False)

    def test_c(self):
        up = [0.1, 0.1, 0.1, 0, 0]
        self.assertEqual(self.f(now=up)[2], True)
        self.assertEqual(self.f(now=up, prev=up)[2], False)  # nicht mehr als prev
        self.assertEqual(self.f(now=[0.1, 0.1, 0, 0, 0])[2], False)  # nur 2
        self.assertEqual(self.f(now=[0.1] * 5, prev=[0.1] * 4 + [0])[2], True)
        self.assertEqual(self.f(now=[0.1] * 5, prev=[0.1] * 5)[2], False)
        self.assertEqual(self.f(now=[-0.1, 0.1, 0.1, 0.1, 0], prev=[-1] * 5)[2], True)
        # Null zählt nicht als positiv
        self.assertEqual(self.f(now=[0, 0, 0, 0.1, 0.1])[2], False)

    def test_tuple_bool(self):
        res = self.f()
        self.assertEqual(res, (False, False, False))
        self.assertTrue(all(type(x) is bool for x in res))

    def test_extremes(self):
        self.assertEqual(self.f(b1=10, r=1e-12)[0], True)
        self.assertEqual(self.f(b0=10, b1=0, r=-1e-12)[1], True)

    def test_invalid(self):
        nan, inf = float("nan"), float("inf")
        bad = [
            dict(v1=0), dict(v0=0), dict(v1=-1), dict(b1=-1), dict(b1=11), dict(b0=11),
            dict(r=nan), dict(r=inf), dict(v0=nan), dict(b1=inf), dict(r=None), dict(r="1"),
            dict(r=True), dict(prev=[0] * 4), dict(now=[0] * 6), dict(now=[nan] * 5),
            dict(prev=[0, 0, 0, 0, None]), dict(now=5), dict(prev=[inf] * 5),
        ]
        for kw in bad:
            with self.subTest(kw=kw):
                with self.assertRaises(ValueError):
                    self.f(**kw)

    def test_generator_input(self):
        self.assertEqual(flags(10, 5, 10, 5, 0, iter([0] * 5), (x for x in [1, 1, 1, 0, 0])),
                         (False, False, True))


if __name__ == "__main__":
    unittest.main()

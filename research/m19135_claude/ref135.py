"""Unabhängige Signalreferenz M19.131–133 (nur synthetische Daten)."""
import math
import unittest


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise TypeError(f"{name}: Zahl erwartet")
    if not math.isfinite(x):
        raise ValueError(f"{name}: nicht endlich")
    return x


def _oi(x, name):
    if x is None:
        return None
    x = _num(x, name)
    if x <= 0:
        raise ValueError(f"{name}: OI muss positiv sein")
    return x


def _rets(seq, name):
    if isinstance(seq, (str, bytes)) or not hasattr(seq, "__len__") or len(seq) != 5:
        raise ValueError(f"{name}: genau fünf Renditen erwartet")
    return [_num(x, f"{name}[{i}]") for i, x in enumerate(seq)]


def flags(v0, b0, v1, b1, r, oi0, oi1, prev, now):
    v0, b0, v1, b1 = (_num(x, n) for x, n in
                      ((v0, "v0"), (b0, "b0"), (v1, "v1"), (b1, "b1")))
    if v0 <= 0 or v1 <= 0:
        raise ValueError("Volumen muss positiv sein")
    if not (0 <= b0 <= v0) or not (0 <= b1 <= v1):
        raise ValueError("Kaufmenge ausserhalb [0, v]")
    r = _num(r, "r")
    oi0, oi1 = _oi(oi0, "oi0"), _oi(oi1, "oi1")
    prev, now = _rets(prev, "prev"), _rets(now, "now")

    c1 = b0 / v0 < 0.5 and v1 - b1 < v0 - b0 and b1 / v1 > b0 / v0
    c2 = None if oi0 is None or oi1 is None else (r > 0 and oi1 < oi0)
    pos_now = sum(x > 0 for x in now)
    c3 = pos_now >= 3 and pos_now > sum(x > 0 for x in prev)
    return (c1, c2, c3)


class T(unittest.TestCase):
    P = [-1, -1, -1, 1, 1]
    N = [1, 1, 1, -1, -1]

    def f(self, **k):
        a = dict(v0=100, b0=40, v1=100, b1=60, r=0.01, oi0=10, oi1=9,
                 prev=self.P, now=self.N)
        a.update(k)
        return flags(**a)

    def test_alle_wahr(self):
        self.assertEqual(self.f(), (True, True, True))

    def test_c1_grenzen(self):
        self.assertFalse(self.f(b0=50)[0])           # genau 0.5 -> nein
        self.assertFalse(self.f(b1=40)[0])           # Verkauf nicht kleiner
        self.assertFalse(self.f(b1=40, v1=100)[0])
        self.assertFalse(self.f(v1=200, b1=100)[0])  # Anteil nicht höher/Verkauf größer

    def test_c1_anteil_gleich(self):
        self.assertFalse(self.f(v0=100, b0=40, v1=60, b1=24)[0])

    def test_c2(self):
        self.assertFalse(self.f(r=0)[1])
        self.assertFalse(self.f(oi1=10)[1])
        self.assertIsNone(self.f(oi0=None)[1])
        self.assertIsNone(self.f(oi1=None)[1])

    def test_c3(self):
        self.assertFalse(self.f(now=[1, 1, -1, -1, -1])[2])
        self.assertFalse(self.f(prev=[1, 1, 1, -1, -1])[2])   # nicht größer
        self.assertFalse(self.f(now=[0, 1, 1, -1, -1])[2])   # Null zählt nicht
        self.assertTrue(self.f(prev=[1, 1, -1, -1, -1])[2])

    def test_ablehnung(self):
        for k in (dict(v0=True), dict(r=float("nan")), dict(v1=float("inf")),
                  dict(v0=0), dict(b0=101), dict(b1=-1), dict(oi0=0),
                  dict(oi1=-1), dict(oi0=float("nan")), dict(oi1=True),
                  dict(prev=[1, 2, 3]), dict(now=[1, 1, 1, 1, True]),
                  dict(now=[1, 1, 1, 1, float("inf")]), dict(r="1")):
            with self.assertRaises((TypeError, ValueError), msg=str(k)):
                self.f(**k)


if __name__ == "__main__":
    unittest.main()

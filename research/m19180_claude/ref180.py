"""Referenz M19.177-178: Marktbreite (B), Volumen (V) und Gewichte.

Annahme (im Auftrag nicht ausdrücklich genannt): Je weniger Signale (B, V)
aktiv sind, desto größer der ALGO-Anteil: keines 100/0, eins 75/25,
beide 50/50 (ALGO/Long). Reine Referenzrechnung, keine Daten, keine Orders.
"""
import math
import unittest


def _check(name, values):
    values = list(values)
    if len(values) != 5:
        raise ValueError(f"{name}: genau fünf Werte erforderlich")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"{name}: nur endliche Zahlen erlaubt")
    return values


def alloc(returns, ratios):
    """Liefert (B, V, ALGOgewicht, Longgewicht), Gewichte als Bruchteil 0..1."""
    returns = _check("returns", returns)
    ratios = _check("ratios", ratios)
    if any(r <= 0 for r in ratios):
        raise ValueError("ratios: nur positive Werte erlaubt")
    b = sum(1 for r in returns if r > 0) >= 3
    v = sum(ratios) / 5 > 1
    algo = {0: 1.0, 1: 0.75, 2: 0.5}[int(b) + int(v)]
    return b, v, algo, 1.0 - algo


class TestAlloc(unittest.TestCase):
    def test_beide(self):
        self.assertEqual(alloc([1, 1, 1, -1, -1], [1.5] * 5), (True, True, 0.5, 0.5))

    def test_nur_b(self):
        self.assertEqual(alloc([1, 1, 1, 0, 0], [0.5] * 5), (True, False, 0.75, 0.25))

    def test_nur_v(self):
        self.assertEqual(alloc([1, 1, -1, 0, 0], [2] * 5), (False, True, 0.75, 0.25))

    def test_keines(self):
        self.assertEqual(alloc([-1] * 5, [0.5] * 5), (False, False, 1.0, 0.0))

    def test_grenzen(self):
        # genau zwei positive: B falsch; Null zählt nicht als positiv
        self.assertFalse(alloc([1, 1, 0, 0, 0], [1] * 5)[0])
        # Mittelwert genau 1: V falsch
        self.assertFalse(alloc([0] * 5, [0.5, 1.5, 1, 1, 1])[1])
        self.assertTrue(alloc([0] * 5, [0.5, 1.5, 1, 1, 1.0001])[1])

    def test_ungueltig(self):
        ok = [1] * 5
        for bad in ([1] * 4, [1] * 6, [1, 1, 1, 1, float("nan")],
                    [1, 1, 1, 1, float("inf")], [1, 1, 1, 1, True]):
            with self.assertRaises(ValueError):
                alloc(bad, ok)
            with self.assertRaises(ValueError):
                alloc(ok, bad)
        for bad in ([0, 1, 1, 1, 1], [-1, 1, 1, 1, 1]):
            with self.assertRaises(ValueError):
                alloc(ok, bad)

    def test_summe_eins(self):
        _, _, a, l = alloc([1, -1, 1, -1, 1], [1.2] * 5)
        self.assertEqual(a + l, 1.0)


if __name__ == "__main__":
    unittest.main()

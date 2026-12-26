"""Unabhängige Referenz für M19.183-184 (nur synthetische Tests, keine Betriebsdaten).

alloc(slow, fast, rule) -> (algo, long, sideways, cash), Bruchteil-Gewichte, Summe 1.
Phasen: "bear", "bull", "sideways".

Regel 183: slow bull -> 50 % ALGO + 50 % Long; slow sideways -> 100 % Sideways;
           sonst (bear) -> 100 % Cash.
Regel 184: wie 183, aber bei slow != fast wird der Satellit zu Cash.
  ANNAHME (im Auftrag nicht definiert): ALGO ist der Kern, alles andere
  (Long-Hälfte bzw. Sideways-Position) ist der Satellit.
"""
import unittest

PHASES = ("bear", "bull", "sideways")


def alloc(slow, fast, rule):
    if slow not in PHASES or fast not in PHASES:
        raise ValueError("unbekannte Phase")
    if rule not in (183, 184):
        raise ValueError("rule muss 183 oder 184 sein")
    if slow == "bull":
        algo, lng, side = 0.5, 0.5, 0.0
    elif slow == "sideways":
        algo, lng, side = 0.0, 0.0, 1.0
    else:
        algo, lng, side = 0.0, 0.0, 0.0
    if rule == 184 and slow != fast:
        lng = side = 0.0
    cash = 1.0 - algo - lng - side
    return (algo, lng, side, cash)


class RefTest(unittest.TestCase):
    def test_183(self):
        self.assertEqual(alloc("bull", "bear", 183), (0.5, 0.5, 0.0, 0.0))
        self.assertEqual(alloc("sideways", "bull", 183), (0.0, 0.0, 1.0, 0.0))
        self.assertEqual(alloc("bear", "bull", 183), (0.0, 0.0, 0.0, 1.0))

    def test_184_gleich(self):
        for p in PHASES:
            self.assertEqual(alloc(p, p, 184), alloc(p, p, 183))

    def test_184_abweichend(self):
        self.assertEqual(alloc("bull", "bear", 184), (0.5, 0.0, 0.0, 0.5))
        self.assertEqual(alloc("sideways", "bull", 184), (0.0, 0.0, 0.0, 1.0))
        self.assertEqual(alloc("bear", "bull", 184), (0.0, 0.0, 0.0, 1.0))

    def test_summe_eins(self):
        for r in (183, 184):
            for s in PHASES:
                for f in PHASES:
                    self.assertAlmostEqual(sum(alloc(s, f, r)), 1.0)

    def test_fehler(self):
        with self.assertRaises(ValueError):
            alloc("x", "bull", 183)
        with self.assertRaises(ValueError):
            alloc("bull", "bull", 185)


if __name__ == "__main__":
    unittest.main()

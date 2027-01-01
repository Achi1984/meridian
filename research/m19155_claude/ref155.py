"""Unabhängige Referenz der Kombinationsregel (M19.153/155).

Rein synthetisch, keine Marktdaten, keine Orders, keine Betriebsänderung.
"""
import unittest

PHASES = ("bear", "sideways", "bull")
FIRSTS = (None, 60, 120, 180)
RULES = (151, 152, 153)


def _check(phase, first, strong, half, rule):
    if phase not in PHASES:
        raise ValueError(f"ungültige phase: {phase!r}")
    if first is not None and (isinstance(first, bool) or first not in FIRSTS):
        raise ValueError(f"ungültiges first: {first!r}")
    for name, val in (("strong", strong), ("half", half)):
        if not isinstance(val, bool):
            raise ValueError(f"{name} muss bool sein: {val!r}")
    if isinstance(rule, bool) or not isinstance(rule, int) or rule not in RULES:
        raise ValueError(f"ungültige rule: {rule!r}")


def decision(phase, first, strong, half, rule):
    """Gibt (Minuten ab Signal oder None, Verkaufsanteil 0/0.5/1) zurück."""
    _check(phase, first, strong, half, rule)
    if rule in (151, 153) and phase == "bear" and first is not None and not strong:
        return (first, 1)
    if rule in (152, 153) and phase == "bull" and half:
        return (120, 0.5)
    return (None, 0)


class DecisionTest(unittest.TestCase):
    def test_151(self):
        for f in (60, 120, 180):
            self.assertEqual(decision("bear", f, False, False, 151), (f, 1))
        self.assertEqual(decision("bear", 60, True, False, 151), (None, 0))
        self.assertEqual(decision("bear", None, False, False, 151), (None, 0))
        self.assertEqual(decision("bull", 60, False, True, 151), (None, 0))
        self.assertEqual(decision("sideways", 60, False, True, 151), (None, 0))

    def test_152(self):
        self.assertEqual(decision("bull", None, True, True, 152), (120, 0.5))
        self.assertEqual(decision("bull", 60, False, True, 152), (120, 0.5))
        self.assertEqual(decision("bull", 60, False, False, 152), (None, 0))
        self.assertEqual(decision("bear", 60, False, True, 152), (None, 0))
        self.assertEqual(decision("sideways", 60, False, True, 152), (None, 0))

    def test_153(self):
        self.assertEqual(decision("bear", 180, False, True, 153), (180, 1))
        self.assertEqual(decision("bear", 180, True, True, 153), (None, 0))
        self.assertEqual(decision("bull", 60, False, True, 153), (120, 0.5))
        self.assertEqual(decision("bull", 60, True, False, 153), (None, 0))
        self.assertEqual(decision("sideways", 60, False, True, 153), (None, 0))

    def test_exhaustive_shape(self):
        import itertools
        for p, f, s, h, r in itertools.product(PHASES, FIRSTS, (True, False), (True, False), RULES):
            m, a = decision(p, f, s, h, r)
            self.assertIn(a, (0, 0.5, 1))
            self.assertEqual(m is None, a == 0)

    def test_invalid(self):
        bad = [
            ("flat", 60, False, False, 151), ("bear", 90, False, False, 151),
            ("bear", True, False, False, 151), ("bear", 60, 1, False, 151),
            ("bear", 60, False, None, 151), ("bear", 60, False, False, 150),
            ("bear", 60, False, False, True), ("bear", 60, False, False, "151"),
            (None, 60, False, False, 151),
        ]
        for args in bad:
            with self.assertRaises(ValueError, msg=str(args)):
                decision(*args)


if __name__ == "__main__":
    unittest.main()

"""M19.185 Referenz: Allokation mit festem 50%-ALGO-Kern. Nur synthetische Tests."""
import unittest

PHASES = ("bear", "bull", "sideways")
ALGO = 0.5
SATELLITE = 0.5


def alloc(slow, fast, rule):
    """Gibt (algo, long, sideways, cash) als Bruchteile zurück (Summe 1)."""
    if slow not in PHASES or fast not in PHASES:
        raise ValueError("Phase muss bear, bull oder sideways sein")
    if rule not in (183, 184):
        raise ValueError("rule muss 183 oder 184 sein")
    if rule == 184 and slow != fast:
        return (ALGO, 0.0, 0.0, SATELLITE)
    if slow == "bull":
        return (ALGO, SATELLITE, 0.0, 0.0)
    if slow == "sideways":
        return (ALGO, 0.0, SATELLITE, 0.0)
    return (ALGO, 0.0, 0.0, SATELLITE)


class AllocTest(unittest.TestCase):
    def test_core_and_sum_always(self):
        for s in PHASES:
            for f in PHASES:
                for r in (183, 184):
                    a = alloc(s, f, r)
                    self.assertEqual(a[0], 0.5)
                    self.assertAlmostEqual(sum(a), 1.0)

    def test_183_follows_slow(self):
        for f in PHASES:
            self.assertEqual(alloc("bull", f, 183), (0.5, 0.5, 0.0, 0.0))
            self.assertEqual(alloc("sideways", f, 183), (0.5, 0.0, 0.5, 0.0))
            self.assertEqual(alloc("bear", f, 183), (0.5, 0.0, 0.0, 0.5))

    def test_184_equal_same_as_183(self):
        for p in PHASES:
            self.assertEqual(alloc(p, p, 184), alloc(p, p, 183))

    def test_184_disagreement_cash(self):
        for s in PHASES:
            for f in PHASES:
                if s != f:
                    self.assertEqual(alloc(s, f, 184), (0.5, 0.0, 0.0, 0.5))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            alloc("bull", "bull", 185)
        with self.assertRaises(ValueError):
            alloc("up", "bull", 183)


if __name__ == "__main__":
    unittest.main()

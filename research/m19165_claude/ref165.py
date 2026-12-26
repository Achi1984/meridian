"""Referenz für konkurrierende Verkäufe (M19.165). Nur synthetisch, keine Betriebsänderung."""
import unittest

RULES = ("P", "fade", "both")


def _rule_met(p, fade, rule):
    if rule == "P":
        return bool(p)
    if rule == "fade":
        return bool(fade)
    if rule == "both":
        return bool(p) and bool(fade)
    raise ValueError(f"unbekannte Regel: {rule!r}")


def schedule(base, first, p, fade, rule):
    """Liste (Minute, Anteil an ursprünglicher Menge), nur vorzeitige Verkäufe.

    base: (None, 0), (120, 0.5) oder (60|120|180, 1).
    first: None oder 60|120|180. Ist die Regel erfüllt, wird der Rest bei first
    vollständig verkauft. Frühere Basisverkäufe bleiben; bei gleicher Minute wird
    vollständig verkauft; Summe nie über 1.
    """
    rule_ok = _rule_met(p, fade, rule)
    bm, bf = base
    out = []
    if bm is not None and bf > 0:
        out.append((bm, float(bf)))
    if first is None or not rule_ok:
        return out
    if bm is not None and bf > 0 and bm < first:
        sold = min(float(bf), 1.0)
    else:
        out = []  # Basis später oder gleichzeitig: vollständig bei first
        sold = 0.0
    rest = round(1.0 - sold, 12)
    if rest > 0:
        out.append((first, rest))
    return out


class ScheduleTest(unittest.TestCase):
    def test_no_first(self):
        self.assertEqual(schedule((None, 0), None, True, True, "both"), [])
        self.assertEqual(schedule((120, 0.5), None, True, True, "P"), [(120, 0.5)])

    def test_rule_not_met(self):
        self.assertEqual(schedule((None, 0), 60, False, True, "P"), [])
        self.assertEqual(schedule((None, 0), 60, True, False, "both"), [])
        self.assertEqual(schedule((None, 0), 60, True, False, "fade"), [])

    def test_rule_met(self):
        self.assertEqual(schedule((None, 0), 60, True, False, "P"), [(60, 1.0)])
        self.assertEqual(schedule((None, 0), 120, False, True, "fade"), [(120, 1.0)])
        self.assertEqual(schedule((None, 0), 180, True, True, "both"), [(180, 1.0)])

    def test_earlier_base_kept(self):
        self.assertEqual(schedule((60, 0.5 + 0.5), 120, True, True, "P"), [(60, 1.0)])
        self.assertEqual(schedule((120, 0.5), 180, True, False, "P"), [(120, 0.5), (180, 0.5)])

    def test_simultaneous_full(self):
        self.assertEqual(schedule((120, 0.5), 120, True, True, "both"), [(120, 1.0)])
        self.assertEqual(schedule((180, 1), 180, True, False, "P"), [(180, 1.0)])

    def test_later_base_replaced(self):
        self.assertEqual(schedule((120, 0.5), 60, True, False, "P"), [(60, 1.0)])

    def test_never_over_one(self):
        for b in [(None, 0), (120, 0.5), (60, 1), (120, 1), (180, 1)]:
            for f in (None, 60, 120, 180):
                for r in RULES:
                    for p in (False, True):
                        for fd in (False, True):
                            s = sum(x for _, x in schedule(b, f, p, fd, r))
                            self.assertLessEqual(s, 1.0 + 1e-12)

    def test_bad_rule(self):
        with self.assertRaises(ValueError):
            schedule((None, 0), 60, True, True, "x")


if __name__ == "__main__":
    unittest.main()

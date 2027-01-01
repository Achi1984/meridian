"""Unabhängige Referenz für Teilverkauf (M19.139). Nur synthetisch, stdlib."""
import unittest


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def split(q):
    """Hälfte von q, abgerundet auf ein Vielfaches von 10 Stück.

    q muss ein positives ganzzahliges Vielfaches von 10 sein.
    """
    if not _is_int(q) or q <= 0 or q % 10:
        raise ValueError("q muss positives ganzzahliges Vielfaches von 10 sein")
    return (q // 2) // 10 * 10


def net(entry_ms, x, q, exits, funding, bp):
    """Gesamt-PnL in USDT einer Long-Position nach Gebühren und Funding.

    exits: [(timestamp_ms, qty, px)], Summe qty muss q ergeben.
    funding: [(timestamp_ms, mark, rate)]; je Teilmenge zählen Events mit
    entry_ms < ts <= Exit-Zeitpunkt dieser Teilmenge. Long zahlt bei
    positiver Rate: Beitrag = -qty * mark * rate.
    Gebühr: bp/10000 vom Umsatz (Einstieg und jeder Exit).
    """
    if q <= 0 or not exits:
        raise ValueError("q und exits müssen positiv/nichtleer sein")
    if sum(e[1] for e in exits) != q or any(e[1] <= 0 for e in exits):
        raise ValueError("exits müssen q vollständig und positiv abdecken")
    if any(e[0] <= entry_ms for e in exits):
        raise ValueError("Exit muss nach Einstieg liegen")
    f = bp / 10000
    total = -x * q * f
    for ts, qty, px in exits:
        total += qty * (px - x) - qty * px * f
        for fts, mark, rate in funding:
            if entry_ms < fts <= ts:
                total -= qty * mark * rate
    return total


class Ref140Test(unittest.TestCase):
    def test_split(self):
        self.assertEqual(split(10), 0)
        self.assertEqual(split(20), 10)
        self.assertEqual(split(30), 10)
        self.assertEqual(split(50), 20)
        self.assertEqual(split(100), 50)
        for bad in (0, -10, 15, 10.0, True):
            with self.assertRaises(ValueError):
                split(bad)

    def test_ohne_gebuehr_funding(self):
        self.assertAlmostEqual(net(0, 100, 10, [(10, 10, 110)], [], 0), 100)

    def test_gebuehr(self):
        # 10 bp: Einstieg 1000*0.001=1, Exit 1100*0.001=1.1
        self.assertAlmostEqual(net(0, 100, 10, [(10, 10, 110)], [], 10), 100 - 1 - 1.1)

    def test_teilverkauf_funding_je_teilmenge(self):
        exits = [(10, 5, 110), (20, 5, 90)]
        funding = [(0, 100, 0.01),   # Einstieg: strikt danach, zählt nicht
                   (10, 100, 0.01),  # bis einschließlich Exit 1: beide
                   (15, 100, 0.01),  # nur Teilmenge 2
                   (20, 100, 0.01),  # Exit 2 einschließlich
                   (21, 100, 0.01)]  # nach allen Exits
        # PnL: 5*10 + 5*(-10) = 0; Funding: T1 1 Event, T2 3 Events
        # 5*100*0.01=5 je Event -> 4 Events = -20
        self.assertAlmostEqual(net(0, 100, 10, exits, funding, 0), -20)

    def test_negatives_funding_gutschrift(self):
        self.assertAlmostEqual(
            net(0, 100, 10, [(10, 10, 100)], [(5, 100, -0.001)], 0), 1.0)

    def test_unvollstaendige_exits(self):
        with self.assertRaises(ValueError):
            net(0, 100, 10, [(10, 5, 110)], [], 0)


if __name__ == "__main__":
    unittest.main()

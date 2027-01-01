import random
import unittest
from datetime import datetime, timedelta, timezone

import m18_ref as m

U = timezone.utc
D = datetime(2024, 3, 10, tzinfo=U)


class Zeit(unittest.TestCase):
    def test_cutoff(self):
        self.assertEqual(m.cutoff(D), datetime(2024, 3, 9, tzinfo=U))
        self.assertTrue(m.is_available(datetime(2024, 3, 9, tzinfo=U), D))
        self.assertFalse(m.is_available(datetime(2024, 3, 9, 0, 0, 1, tzinfo=U), D))

    def test_d_ungueltig(self):
        with self.assertRaises(ValueError):
            m.cutoff(datetime(2024, 3, 10, 1, tzinfo=U))
        with self.assertRaises(ValueError):
            m.cutoff(datetime(2024, 3, 10))

    def test_funding(self):
        c = m.cutoff(D)
        self.assertEqual(m.last_funding(D, [(c - timedelta(hours=8), 0.01),
                                            (c + timedelta(hours=8), 0.5)]), 0.01)
        self.assertIsNone(m.last_funding(D, [(c - timedelta(hours=8, seconds=1), 0.01)]))
        self.assertEqual(m.last_funding(D, [(c - timedelta(hours=9), 1),
                                            (c, 0.0)]), 0.0)  # 0 ist gültig, nicht None
        self.assertIsNone(m.last_funding(D, []))

    def test_oi(self):
        c = m.cutoff(D)
        self.assertEqual(m.oi_change(D, {c: 120, c - m.DAY: 100}), 20)
        self.assertIsNone(m.oi_change(D, {c: 120}))
        self.assertIsNone(m.oi_change(D, {c: 120, c - m.DAY: None}))

    def test_stopp(self):
        self.assertTrue(m.date_allowed(datetime(2026, 12, 31, 23, 59, tzinfo=U)))
        self.assertFalse(m.date_allowed(datetime(2027, 1, 1, tzinfo=U)))


class Merkmale(unittest.TestCase):
    def test_breadth(self):
        self.assertEqual(m.breadth([0.1, -0.2, 0.0, None, 0.3]), 0.5)  # 2 von 4
        self.assertIsNone(m.breadth([None]))

    def test_volume(self):
        self.assertEqual(m.volume_ratio([10] * 20 + [25]), 2.5)
        self.assertIsNone(m.volume_ratio([10] * 19 + [None, 5]))
        self.assertIsNone(m.volume_ratio([10] * 20))
        self.assertIsNone(m.volume_ratio([0] * 20 + [5]))
        self.assertEqual(m.median_volume_ratio(
            [[10] * 20 + [20], [10] * 20 + [5], [10] * 20 + [30], [1] * 3]), 2.0)

    def test_alt_share(self):
        # gestern: BTC 50, ETH 30, A 20 -> Alt 0,2 ; heute: 40,30,30 -> 0,3 ; R=+0,1
        r = m.alt_share_change({"BTC": 40, "ETH": 30, "A": 30},
                               {"BTC": 50, "ETH": 30, "A": 20}, {"A"})
        self.assertAlmostEqual(r, 0.1)

    def test_alt_share_fester_korb(self):
        # B ist gestern nicht vorhanden -> bleibt aus dem Korb, sonst wäre R verzerrt
        r = m.alt_share_change({"BTC": 40, "ETH": 30, "A": 30, "B": 100},
                               {"BTC": 50, "ETH": 30, "A": 20}, {"A", "B"})
        self.assertAlmostEqual(r, 0.1)
        self.assertIsNone(m.alt_share_change({"A": 1}, {}, {"A"}))


class Regeln(unittest.TestCase):
    def test_long_short_grenzen(self):
        self.assertTrue(m.long_rule(0.51, 0.02, 0.01, 0.001))
        self.assertFalse(m.long_rule(0.5, 0.02, 0.01, 0.001))   # B > 50 strikt
        self.assertFalse(m.long_rule(0.6, 0.01, 0.01, 0.001))   # E > C strikt
        self.assertFalse(m.long_rule(0.6, 0.02, 0.01, 0.0))
        self.assertTrue(m.short_rule(0.49, -0.02, -0.01, -0.001))
        self.assertFalse(m.short_rule(0.5, -0.02, -0.01, -0.001))
        self.assertFalse(m.short_rule(0.4, -0.01, -0.01, -0.1))
        self.assertFalse(m.long_rule(None, 0.02, 0.01, 0.1))
        self.assertFalse(m.short_rule(0.4, -0.02, -0.01, None))

    def test_pause(self):
        self.assertTrue(m.pause_rule(1.01, 0.01, -0.02))
        self.assertTrue(m.pause_rule(1.5, -0.01, 0.02))
        self.assertFalse(m.pause_rule(1.0, 0.01, -0.02))   # V>1 strikt
        self.assertFalse(m.pause_rule(2, 0.01, 0.02))      # gleiche Vorzeichen
        self.assertFalse(m.pause_rule(2, 0.0, 0.02))       # Null ist nicht gegenläufig
        self.assertFalse(m.pause_rule(None, 0.01, -0.02))

    def test_flags(self):
        f = m.indicator_flags(0.6, 1.0, None, -0.01, 0.02, 0.0, 5)
        self.assertEqual(f, {"B>50%": True, "V>1": False, "R>0": None, "C>0": False,
                             "E>0": True, "E>C": True, "F>0": False, "O>0": True})


class Kontrast(unittest.TestCase):
    def test_kontrast(self):
        t = [(True, 4.0), (True, 2.0), (False, 1.0), (False, -1.0), (None, 99.0)]
        self.assertEqual(m.contrast(t), 3.0 - 0.0)
        self.assertIsNone(m.contrast([(True, 1.0), (None, 2.0)]))
        self.assertIsNone(m.contrast([]))


class Bootstrap(unittest.TestCase):
    def test_blockziehung(self):
        class R:  # feste Startpunkte 3, 1
            def __init__(s): s.v = iter([3, 1])
            def randrange(s, n): return next(s.v)
        # n=6, Block 4 -> 2 Blöcke: [3,4,5,0] und [1,2,3,4] -> gekürzt auf 6
        self.assertEqual(m.circular_block_indices(6, 4, R()), [3, 4, 5, 0, 1, 2])

    def test_blockziehung_umbruch_und_laenge(self):
        rng = random.Random(1)
        for n in (1, 3, 4, 5, 10):
            idx = m.circular_block_indices(n, 4, rng)
            self.assertEqual(len(idx), n)
            self.assertTrue(all(0 <= i < n for i in idx))

    def test_leere_wochen_bleiben(self):
        weeks = [[1.0], [], [], [2.0]]
        rng = random.Random(0)
        seen_empty = any(weeks[i] == [] for _ in range(50)
                         for i in m.circular_block_indices(4, 4, rng))
        self.assertTrue(seen_empty)

        def stat(ws):  # Mittel pro Kalenderwoche, leere Woche = 0
            return sum(sum(w) for w in ws) / len(ws)
        self.assertEqual(stat(weeks), 0.75)

    def test_p_wert(self):
        mean = lambda ws: sum(sum(w) for w in ws) / len(ws)
        konst = [[0.0]] * 12
        # T = 0: |T*-T| >= 0 immer -> p = 1
        self.assertEqual(m.block_bootstrap_p(konst, mean, draws=200), 1.0)
        starke = [[10.0 + (i % 2)] for i in range(24)]
        p = m.block_bootstrap_p(starke, mean, draws=2000, seed=3)
        self.assertGreaterEqual(p, 1 / 2001)
        self.assertLessEqual(p, 1.0)
        self.assertIsNone(m.block_bootstrap_p([[]], lambda ws: None, draws=5))
        self.assertEqual(m.block_bootstrap_p(starke, mean, draws=500, seed=9),
                         m.block_bootstrap_p(starke, mean, draws=500, seed=9))


class Holm(unittest.TestCase):
    def test_handrechnung(self):
        # Familie 4: p = .01,.02,.03,.04 -> 4*.01=.04, 3*.02=.06, 2*.03=.06, 1*.04=.04->max .06
        r = m.holm({"a": 0.01, "b": 0.02, "c": 0.03, "d": 0.04}, family=4)
        self.assertAlmostEqual(r["a"], 0.04)
        self.assertAlmostEqual(r["b"], 0.06)
        self.assertAlmostEqual(r["c"], 0.06)
        self.assertAlmostEqual(r["d"], 0.06)

    def test_fehlende_tests_als_eins(self):
        # Familie 48, ein Test mit p=0,001 -> 48*0,001 = 0,048 ; ohne Auffüllung wäre es 0,001
        r = m.holm({"a": 0.001}, family=48)
        self.assertAlmostEqual(r["a"], 0.048)
        r = m.holm({"a": 0.001, "b": None}, family=48)
        self.assertAlmostEqual(r["a"], 0.048)
        self.assertEqual(r["b"], 1.0)
        self.assertEqual(set(r), {"a", "b"})

    def test_deckel_und_grenze(self):
        self.assertEqual(m.holm({"a": 0.5}, family=48)["a"], 1.0)
        with self.assertRaises(ValueError):
            m.holm({str(i): 0.5 for i in range(5)}, family=4)

    def test_standardfamilie(self):
        self.assertEqual(m.HOLM_FAMILY, 48)
        self.assertAlmostEqual(m.holm({"a": 0.0005})["a"], 0.024)


class Robustheit(unittest.TestCase):
    T = [dict(week=1, net=5.0, cost=1.0), dict(week=1, net=-1.0, cost=1.0),
         dict(week=2, net=3.0, cost=1.0), dict(week=3, net=-2.0, cost=1.0),
         dict(week=4, net=1.0, cost=1.0)]

    def test_kosten(self):
        self.assertEqual(m.robustness(self.T, doubled=True), [4.0, -2.0, 2.0, -3.0, 0.0])

    def test_wochen(self):
        # Wochen-PnL: 1:4, 2:3, 3:-2, 4:1 ; beste 2 positive = Wochen 1 und 2
        self.assertEqual(m.robustness(self.T, weeks_off=True, drop_weeks=2), [-2.0, 1.0])

    def test_trades(self):
        self.assertEqual(m.robustness(self.T, trades_off=True, drop_trades=2),
                         [-1.0, -2.0, 1.0])

    def test_kombiniert(self):
        # Kosten: 4,-2,2,-3,0 ; Wochen-PnL 1:2, 2:2, 3:-3, 4:0 -> beste 1 Woche (Gleichstand
        # -> kleinere Woche 1) weg -> 2,-3,0 ; bester positiver Trade (2) weg -> -3,0
        self.assertEqual(m.robustness(self.T, doubled=True, weeks_off=True,
                                      trades_off=True, drop_weeks=1, drop_trades=1),
                         [-3.0, 0.0])

    def test_eingabe_unveraendert(self):
        m.robustness(self.T, doubled=True)
        self.assertEqual(self.T[0]["net"], 5.0)


if __name__ == "__main__":
    unittest.main()

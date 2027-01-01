import unittest
from pt_counter import Opp, pt01, pt02, evaluate

T, F, M = True, False, None


class Cases(unittest.TestCase):
    def test_1_keine_trades(self):  # Handrechnung: 0 Trades, Netto 0, Netto/Trade nicht definiert
        u = [Opp("a", 1, (T, T, F, F, F), 2.0), Opp("b", 2, (T, F, T, F, F), -1.0)]
        r = evaluate(u, pt01)
        self.assertEqual((r["taken"], r["net_per_opp"], r["net_per_trade"]), (0, 0.0, None))
        self.assertEqual(r["base_net_per_opp"], 0.5)      # (2-1)/2
        self.assertEqual(r["delta_per_opp"], -0.5)         # Kein Gewinn, Regel 'handelt' nicht

    def test_2_verlustfilter(self):  # Baseline +1-2-2+1 = -2; PT01 nimmt nur 2 Gewinner
        u = [Opp("a", 1, (T, T, T, T, F), 1.0), Opp("b", 2, (T, F, F, F, F), -2.0),
             Opp("c", 3, (T, F, T, F, F), -2.0), Opp("d", 4, (T, T, T, F, T), 1.0)]
        r = evaluate(u, pt01)
        self.assertEqual((r["base_net"], r["taken_net"], r["avoided_net"]), (-2.0, 2.0, -4.0))
        self.assertEqual((r["net_per_opp"], r["net_per_trade"]), (0.5, 1.0))
        self.assertEqual(r["delta_per_opp"], 1.0)

    def test_3_gewinnfilter(self):  # Filter vermeidet Gewinner: Verschlechterung
        u = [Opp("a", 1, (T, T, T, T, F), -1.0), Opp("b", 2, (T, F, F, F, F), 3.0),
             Opp("c", 3, (T, F, F, T, F), 3.0)]
        r = evaluate(u, pt01)
        self.assertEqual((r["avoided"], r["avoided_net"], r["taken_net"]), (2, 6.0, -1.0))
        self.assertAlmostEqual(r["delta_per_opp"], -2.0)   # (-1-5)/3

    def test_4_fehlende_daten_kein_selektionsgewinn(self):
        # c: Verlust, Faktor fehlt -> als 'nicht erfuellt' vermieden. d: Faktor fehlt, aber 4 echte T.
        u = [Opp("a", 1, (T, T, T, T, T), 1.0), Opp("b", 2, (T, T, T, T, T), 1.0),
             Opp("c", 3, (T, T, T, M, F), -2.0), Opp("d", 4, (T, T, T, M, T), 2.0)]
        r = evaluate(u, pt01)
        self.assertEqual((r["taken_net"], r["avoided_net"], r["N"]), (4.0, -2.0, 4))
        self.assertEqual((r["net_per_opp"], r["base_net_per_opp"]), (1.0, 0.5))
        # der gesamte Vorteil (+0.5/Gelegenheit) stammt aus der Datenluecke bei c -> nicht werten
        self.assertEqual((r["missing_factor_excluded"], r["avoided_net_missing"]), (1, -2.0))
        self.assertEqual(r["delta_per_opp"], 0.5)
        # Nenner-Falle: c ersatzlos streichen ergaebe 4/3 statt 1.0 -> unzulaessig
        self.assertGreater(4.0 / 3, r["net_per_opp"])

    def test_5_fehlende_ausfuehrung(self):  # net None: nie Trade, nie Gewinn/Verlust, im Nenner
        u = [Opp("a", 1, (T, T, T, T, T), None), Opp("b", 2, (T, T, T, T, F), 1.0)]
        r = evaluate(u, pt01)
        self.assertEqual((r["taken"], r["taken_net"], r["N"], r["net_per_opp"]), (1, 1.0, 2, 0.5))

    def test_6_korrelation_cluster(self):  # 3 Signale desselben Ereignisses: ein Risikoslot
        u = [Opp("a", 1, (T, T, T, T, T), -1.0, "X"), Opp("b", 1, (T, T, T, T, F), -1.0, "X"),
             Opp("c", 1, (T, T, T, F, T), -1.0, "X"), Opp("d", 5, (T, F, F, F, F), 1.0, "Y")]
        raw = evaluate(u, pt01)
        cap = evaluate(u, pt01, cap=True)
        self.assertEqual(raw["taken_net"], -3.0)           # ohne Deckel dreifacher Verlust
        self.assertEqual((cap["taken_net"], cap["taken"], cap["base_trades"]), (-1.0, 1, 2))

    def test_7_top5_stress(self):  # Gewinn des Filters haengt an 5 Ausreissern
        u = [Opp(f"w{i}", i, (T, T, T, T, T), 10.0) for i in range(5)]
        u += [Opp(f"l{i}", 10 + i, (T, T, T, T, T), -1.0) for i in range(5)]
        u += [Opp(f"x{i}", 20 + i, (T, F, F, F, F), 0.5) for i in range(10)]
        r = evaluate(u, pt01)
        self.assertEqual((r["taken_net"], r["taken_ex_top5"]), (45.0, -5.0))
        self.assertEqual((r["base_net"], r["base_ex_top5"]), (50.0, 0.0))

    def test_8_pt02_einzelne_ablation(self):
        o = Opp("a", 1, (T, T, T, F, F), 1.0)  # nur 3 von 5: PT01 nein
        self.assertFalse(pt01(o))
        # F3 weg -> (BOS,F1,F2,F4)=T,T,T,F -> 3 von 4: ja. F1 weg -> T,T,F,F -> 2: nein
        self.assertTrue(pt02(o, 3))
        self.assertTrue(pt02(o, 4))
        self.assertFalse(pt02(o, 1))
        self.assertFalse(pt02(o, 2))
        nb = Opp("b", 2, (F, T, T, T, T), 1.0)  # ohne BOS nie, auch bei 4 Nicht-BOS
        self.assertFalse(any(pt02(nb, d) for d in range(1, 5)) or pt01(nb))


if __name__ == "__main__":
    unittest.main()

"""Reproduzierbarer Test der M5-Gegenrechnung.

Aufruf (aus dem Projektstamm):  python3 -B -m unittest discover -s research/m5-audit -v
Prüft: Fixtures gegen die Blob-/Datei-Prüfsummen, Neuberechnung aller Kennzahlen aus Einzelabschlüssen,
Übereinstimmung mit der unveränderten Inventur (variants.csv) und die Plausibilität von Gebühren/Funding.
"""
import csv, hashlib, json, math, subprocess, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit  # noqa: E402

INV = HERE.parent / "paper-inventory-2026-12-30"


class M5Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = audit.main()

    def test_stats_known_values(self):
        s = audit.stats([10.0, -4.0, 6.0, 1.0, 2.0], 100)
        self.assertAlmostEqual(s["net"], 15.0)
        self.assertAlmostEqual(s["profit_factor"], 19 / 4)
        self.assertAlmostEqual(s["net_ex_top3"], 15 - 18)  # 10+6+2 entfernt
        self.assertAlmostEqual(s["max_dd_closed_usdt"], 4.0)
        self.assertAlmostEqual(s["flip_p"], audit.flip_p([10.0, -4.0, 6.0, 1.0, 2.0]))

    def test_flip_p_exact_small(self):
        self.assertEqual(audit.flip_p([1.0]), 1.0)  # beide Vorzeichen gleich extrem
        self.assertEqual(audit.flip_p([1.0, 1.0]), 0.5)

    def test_wld_fixture_checksum(self):
        d = json.loads((HERE / "data" / "wld-baseline.json").read_text())
        sums = dict(l.split()[::-1] for l in (INV / "input-sha256.txt").read_text().splitlines() if l.strip())
        self.assertEqual(d["sha256"], sums["paper/wld-breakout-forward.json"])

    def test_algo_fixture_refs(self):
        refs = dict(l.split() for l in (INV / "refs.txt").read_text().splitlines() if l.strip())
        for n in ("algo-120", "algo-240"):
            d = json.loads((HERE / "data" / f"{n}.json").read_text())
            self.assertEqual(d["commit"], refs[f"v12-{n}"])
            self.assertIn("state.json", d["blobs"])
            self.assertEqual(d["state"]["closed"], len(d["exits"]))

    def test_matches_inventory(self):
        for k, v in self.res["inventory_compare"].items():
            self.assertTrue(all(v["match"].values()), (k, v["match"]))

    def test_recomputation_identities(self):
        for k in ("algo-120", "algo-240"):
            r = self.res[k]
            self.assertLess(r["recalc_gross_max_abs_err"], 1e-9)
            self.assertLess(r["recalc_net_max_abs_err"], 1e-9)
            self.assertAlmostEqual(r["fee_bp_min"], 7.0, places=9)
            self.assertAlmostEqual(r["fee_bp_max"], 7.0, places=9)
            self.assertTrue(r["state_net_matches"] and r["state_closed_matches"])
            self.assertIsNone(r["open_position"])
            self.assertTrue(r["funding_consistent"])
        w = self.res["wld"]
        self.assertLess(w["recalc_net_max_abs_err"], 1e-9)
        self.assertTrue(w["summary_matches"] and w["funding_consistent"])
        self.assertEqual(w["expected_bars"], w["forward_bars"])

    def test_pinned_numbers(self):
        a, b, w = self.res["algo-120"], self.res["algo-240"], self.res["wld"]
        self.assertEqual((a["n"], b["n"], w["n"]), (9, 8, 22))
        self.assertAlmostEqual(a["top3_share_of_gross_profit"], 0.7168, places=4)
        self.assertAlmostEqual(b["top3_share_of_gross_profit"], 0.8337, places=4)
        self.assertAlmostEqual(w["top3_share_of_gross_profit"], 0.4641, places=4)
        self.assertLess(b["net_ex_top3"], 0)
        self.assertLess(w["net_ex_top3"], 0)
        self.assertGreater(a["net_ex_top3"], 0)
        self.assertAlmostEqual(b["stress_net"], b["net_double_fees"], places=9)  # Stress im Journal = doppelte Gebühren
        self.assertEqual(self.res["algo_overlap"]["shared"], 8)
        self.assertTrue(self.res["algo_overlap"]["lab150_same_net_as_240"])

    def test_results_file_is_current(self):
        on_disk = json.loads((HERE / "results.json").read_text())
        self.assertEqual(on_disk, json.loads(json.dumps(self.res, sort_keys=True)))

    def test_inventory_inputs_unchanged(self):
        # Die Inventur wird nur gelesen: im Git-Index/Arbeitsbaum darf dort nichts abweichen.
        out = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "--", str(INV)],
                             capture_output=True, text=True)
        if out.returncode == 0:
            self.assertEqual(out.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()

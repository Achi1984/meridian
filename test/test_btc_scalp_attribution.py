import copy
import json
import math
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/research"))
import attribute_btc_scalp as attribution


def trade(at, side, raw_entry, raw_exit, reason="timeout"):
    entry = raw_entry * (1 + side * attribution.IMPACT)
    exit_price = raw_exit * (1 - side * attribution.IMPACT)
    quantity = attribution.NOTIONAL_USDT / entry
    pnl = quantity * (side * (exit_price - entry) - attribution.FEE * (entry + exit_price))
    return dict(at=at, side=side, entry=entry, exitBar=at, exit=exit_price, reason=reason, pnl=pnl)


def snapshot(trades, cursor, closed=None, balance=None):
    return dict(start=60000, cursor=cursor, asOf=cursor + 1000, basis="Minute replay",
                closed=len(trades) if closed is None else closed,
                balance=1000 + math.fsum(t["pnl"] for t in trades) if balance is None else balance,
                trades=copy.deepcopy(trades))


class AttributionTests(unittest.TestCase):
    def test_long_short_and_breakdowns_reconcile(self):
        long = trade(60000, 1, 100, 102, "target")
        short = trade(180000, -1, 100, 98, "stop")
        result = attribution.analyze([snapshot([long, short], 240000)])["arms"]["baseline"]
        self.assertEqual(result["scope"], "fully_recovered_lifetime")
        self.assertEqual(result["by_side"]["1"]["count"], 1)
        self.assertEqual(result["by_side"]["-1"]["count"], 1)
        self.assertEqual(result["by_exit_reason"]["target"]["count"], 1)
        self.assertEqual(result["by_exit_reason"]["stop"]["count"], 1)
        amounts = result["total"]["usdt"]
        self.assertAlmostEqual(amounts["gross_raw_move"], 200 / long["entry"] + 200 / short["entry"])
        self.assertAlmostEqual(amounts["impact_cost"], sum(
            100 / t["entry"] * attribution.IMPACT * 202 if t["side"] == 1
            else 100 / t["entry"] * attribution.IMPACT * 198 for t in (long, short)))
        self.assertAlmostEqual(amounts["recorded_net"], long["pnl"] + short["pnl"])
        self.assertAlmostEqual(amounts["reconciliation_residual"], 0)
        self.assertTrue(result["lifetime_balance_reconciled"])

    def test_duplicate_snapshots_and_mark_annotations(self):
        row = trade(60000, 1, 100, 99)
        first = snapshot([row], 120000)
        second = copy.deepcopy(first)
        second["asOf"] += 1000
        first["trades"][0]["peak"] = {"netLower": 1}
        second["trades"][0]["peak"] = {"netLower": 2}
        result = attribution.analyze([first, second])["arms"]["baseline"]
        self.assertEqual(result["recovered_count"], 1)
        second["trades"][0]["reason"] = "stop"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            attribution.analyze([first, second])
        first["trades"].append(copy.deepcopy(first["trades"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            attribution.analyze([first])

    def test_partial_archive_and_open_position_closed_after_snapshot(self):
        missing = trade(60000, 1, 100, 101)
        retained = trade(180000, -1, 100, 99)
        later = trade(300000, 1, 100, 100)
        later["exitBar"] = 420000
        first = snapshot([retained], 360000, closed=2,
                         balance=1000 + missing["pnl"] + retained["pnl"])
        first["position"] = {k: later[k] for k in ("at", "entry", "side")}
        second = snapshot([retained, later], 480000, closed=3,
                          balance=first["balance"] + later["pnl"])
        result = attribution.analyze([first, second])["arms"]["baseline"]
        self.assertEqual((result["scope"], result["recovered_count"], result["missing_count"]),
                         ("retained_sample", 2, 1))
        self.assertFalse(result["lifetime_balance_reconciled"])
        self.assertAlmostEqual(result["unexplained_lifetime_net_usdt"], missing["pnl"])
        second["closed"] += 1
        with self.assertRaisesRegex(ValueError, "incomplete balance"):
            attribution.analyze([first, second])
        second["closed"] -= 1
        second["trades"] = [retained]
        second["closed"] -= 1
        second["balance"] = first["balance"]
        with self.assertRaisesRegex(ValueError, "prior open position"):
            attribution.analyze([first, second])

    def test_timeout_arms_reconcile_separately_and_config_is_fixed(self):
        baseline = trade(60000, 1, 100, 101)
        arm_trade = trade(120000, -1, 100, 99)
        first = snapshot([baseline], 180000)
        first["timeoutComparison"] = {
            "start": 60000,
            "arms": {
                "10": {"closed": 1, "balance": 1000 + arm_trade["pnl"], "trades": [arm_trade],
                       "config": {"hold": 10}},
                "20": {"closed": 0, "balance": 1000, "trades": []},
            },
        }
        result = attribution.analyze([first])["arms"]
        self.assertEqual(result["baseline"]["total"]["count"], 1)
        self.assertEqual(result["timeout_10"]["total"]["count"], 1)
        self.assertEqual(result["timeout_20"]["total"]["count"], 0)
        second = copy.deepcopy(first)
        second["timeoutComparison"]["arms"]["10"]["config"]["hold"] = 20
        with self.assertRaisesRegex(ValueError, "campaign or config"):
            attribution.analyze([first, second])

    def test_invalid_inputs_and_campaign_changes(self):
        row = trade(60000, 1, 100, 99)
        first = snapshot([row], 120000)
        for field, value in (("start", 120000), ("config", {"fee": 0.1}), ("basis", "different")):
            second = copy.deepcopy(first)
            second[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                attribution.analyze([first, second])
        for field, value in (("at", True), ("exitBar", 120000), ("entry", float("nan")),
                             ("exit", -1), ("side", True), ("reason", "other"), ("pnl", 5)):
            invalid = copy.deepcopy(first)
            invalid["trades"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                attribution.analyze([invalid])
        invalid = copy.deepcopy(first)
        invalid["balance"] += 1
        with self.assertRaisesRegex(ValueError, "lifetime balance"):
            attribution.analyze([invalid])
        invalid = copy.deepcopy(first)
        invalid["asOf"] = 0
        with self.assertRaisesRegex(ValueError, "timestamps"):
            attribution.analyze([invalid])
        with self.assertRaisesRegex(ValueError, "not ordered"):
            attribution.analyze([first, snapshot([], 60000)])

    def test_cli_rejects_bad_json_and_reports_result(self):
        cli = ROOT / "scripts/research/attribute_btc_scalp.py"
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "snapshot.json"
            path.write_text(json.dumps(snapshot([trade(60000, 1, 100, 100)], 120000)))
            result = subprocess.run([sys.executable, str(cli), str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["arms"]["baseline"]["recovered_count"], 1)
            for content in ('{"start": 1, "start": 2}', '{"start": NaN}', '{'):
                path.write_text(content)
                result = subprocess.run([sys.executable, str(cli), str(path)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()

import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import summarize_btc_eth_reversion_evidence as evidence


def signal(identifier, base, *, complete=False):
    return {
        "id": identifier, "exitAt": 1, "referenceMoveUSDT": base + 1,
        "baseFillCashflowUSDT": base, "stressFillCashflowUSDT": base - 2,
        "netUSDT": base if complete else None,
    }


class EvidenceSummaryTest(unittest.TestCase):
    def test_matched_differences_not_difference_of_unpaired_medians(self):
        result = {
            "ruleset": evidence.RULESET,
            "signalTrades": [signal("a", 10), signal("b", 20), signal("unmatched", -100),
                             {"id": "censored", "exitAt": None}],
            "controlDraws": [
                {"draw": 1, "trades": [
                    {"matchedSignalId": "b", "baseFillCashflowUSDT": 19},
                    {"matchedSignalId": "a", "baseFillCashflowUSDT": 5},
                ]},
                {"draw": 2, "trades": [
                    {"matchedSignalId": "b", "baseFillCashflowUSDT": 24},
                ]},
                {"draw": 3, "trades": []},
            ],
        }
        summary = evidence.summarize(result)
        self.assertEqual(summary["completed"], 3)
        self.assertEqual(summary["table"][1][1:], (-70, 10, 2))
        self.assertEqual(summary["draws"], [(1, 2, 3.0), (2, 1, -4), (3, 0, None)])
        self.assertEqual(summary["positive_draws"], 1)
        self.assertEqual(summary["median_draw_medians"], -0.5)
        self.assertEqual(summary["funding_status"], "MISSING_FUNDING")
        self.assertEqual(summary["funding_complete"], 0)
        self.assertEqual(summary["control_count"], 3)
        self.assertEqual(summary["controls_funding_complete"], 0)
        result["controlDraws"][0]["trades"].append(
            {"matchedSignalId": "a", "baseFillCashflowUSDT": 0}
        )
        with self.assertRaisesRegex(ValueError, "duplicate matchedSignalId"):
            evidence.summarize(result)

    def test_unknown_signal_and_wrong_ruleset_fail(self):
        result = {"ruleset": evidence.RULESET, "signalTrades": [signal("a", 1)],
                  "controlDraws": [{"draw": 1, "trades": [
                      {"matchedSignalId": "missing", "baseFillCashflowUSDT": 0}]}]}
        with self.assertRaisesRegex(ValueError, "matchedSignalId"):
            evidence.summarize(result)
        result["ruleset"] = "other"
        with self.assertRaisesRegex(ValueError, "ruleset"):
            evidence.summarize(result)

    def test_input_hash_and_replay_hash_and_ruleset_are_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "input.json"
            replay = Path(directory) / "replay.py"
            bundle.write_text(json.dumps({}))
            replay.write_text("RULESET = 'wrong'\n")
            input_hash = hashlib.sha256(bundle.read_bytes()).hexdigest()
            replay_hash = hashlib.sha256(replay.read_bytes()).hexdigest()
            with patch.object(evidence.sys, "argv", ["summary", str(bundle), "--replay", str(replay)]):
                with contextlib.redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(evidence.main(), 2)
                    self.assertIn("SHA-256 mismatch", errors.getvalue())
                with patch.object(evidence, "INPUT_SHA256", input_hash):
                    with contextlib.redirect_stderr(io.StringIO()) as errors:
                        self.assertEqual(evidence.main(), 2)
                        self.assertIn("SHA-256 mismatch", errors.getvalue())
                    with patch.object(evidence, "REPLAY_SHA256", replay_hash):
                        with contextlib.redirect_stderr(io.StringIO()) as errors:
                            self.assertEqual(evidence.main(), 2)
                            self.assertIn("ruleset", errors.getvalue())

    def test_command_reports_synthetic_discrepancies(self):
        result = {"ruleset": evidence.RULESET, "signalTrades": [signal("a", 10)],
                  "controlDraws": [{"draw": 1, "trades": [
                      {"matchedSignalId": "a", "baseFillCashflowUSDT": 7}]}]}
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "input.json"
            replay = Path(directory) / "replay.py"
            bundle.write_text("{}")
            replay.write_text(f"RULESET = {evidence.RULESET!r}\n"
                              f"def replay(payload, *, seed, control_draws):\n"
                              f"    return {result!r}\n")
            with patch.object(evidence.sys, "argv", ["summary", str(bundle), "--replay", str(replay)]), \
                 patch.object(evidence, "INPUT_SHA256", hashlib.sha256(bundle.read_bytes()).hexdigest()), \
                 patch.object(evidence, "REPLAY_SHA256", hashlib.sha256(replay.read_bytes()).hexdigest()), \
                 contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(evidence.main(), 1)
                self.assertIn("MISSING_FUNDING", output.getvalue())
                self.assertIn("1 | 1 | 3.00000000", output.getvalue())
                self.assertIn("Discrepancies:", output.getvalue())


if __name__ == "__main__":
    unittest.main()

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import altcoin_early_warning as radar
from altcoin_forward_warning import forward
from test_altcoin_early_warning import iso, replay, row
import publish_spot_discovery as pub
from test_publish_spot_discovery import Git


def run(publications):
    prior = receipt = None
    outputs = []
    for sha, publication, snapshot in publications:
        state, output = forward(snapshot, prior, receipt)
        prior = json.loads(json.dumps(state))  # restart between every publication
        receipt = (sha, publication)
        outputs.append(output["coins"]["ethereum"])
    return outputs


class ForwardTest(unittest.TestCase):
    def test_confirm_at_original_git_time_and_only_once_across_restart(self):
        pubs = list(replay(28, duplicate=True))
        events = run(pubs)
        self.assertEqual(sum(r["status"] == "candidate" for r in events), 1)
        warning, = [r["previousWarning"] for r in events if "previousWarning" in r]
        historical, = radar.study(pubs)["warnings"]
        self.assertEqual((warning["evidenceCommit"], warning["evidenceAvailableMs"]),
                         (historical["commit"], historical["availableMs"]))
        self.assertNotEqual(warning["evidenceAvailableMs"], warning["candleEndMs"])

    def test_warmup_and_late_receipt_excluded(self):
        pubs = list(replay(14))
        self.assertEqual(run(pubs)[0]["baselineBars"], 0)
        for i in (0, 12):
            with self.subTest(i=i):
                changed = list(pubs)
                sha, _, report = changed[i]
                changed[i] = sha, (i + 1) * radar.STEP + 2 * radar.STEP + 1, report
                out = run(changed)
                self.assertEqual(out[i + 1]["previousStatus"], "publication_outside_window")
                self.assertFalse(any("previousWarning" in r for r in out))

    def test_no_retroactive_input_or_market_mixing(self):
        pubs = list(replay(14, skip=(5,)))
        sha, _, report = pubs[-1]
        pubs.append((sha, 15 * radar.STEP, {"observedAt": iso(15 * radar.STEP),
                     "assets": [row(13 * radar.STEP, 102, 30)]}))
        self.assertEqual(run(pubs)[-1]["status"], "duplicate_or_old")
        self.assertFalse(any(r["status"] == "candidate" for r in run(pubs)))
        mixed = list(replay(14))
        asset = mixed[5][2]["assets"][0]["intervals"]
        for item in (asset["market"], asset["fiveMinute"]):
            item["symbol"] = "ETHUSDT"
            item["exchange"] = "binance"
        self.assertFalse(any(r["status"] == "candidate" for r in run(mixed)))

    def test_duplicate_identity_and_missing_receipt_do_not_emit(self):
        pubs = list(replay(14))
        pubs[12][2]["assets"] *= 2
        self.assertEqual(run(pubs)[12]["status"], "unavailable")
        state = receipt = None
        for sha, publication, snapshot in replay(13):
            state, _ = forward(snapshot, state, receipt)
            receipt = sha, publication
        state, report = forward(list(replay(14))[-1][2], state, None)
        self.assertEqual(report["coins"]["ethereum"]["previousStatus"], "publication_time_unknown")
        self.assertGreater(state["coins"]["ethereum"]["unknownCooldownUntilMs"], receipt[1] + radar.HOUR)
        self.assertNotIn("previousWarning", report["coins"]["ethereum"])

    def test_receipt_fallback_keeps_old_dashboard_readable(self):
        git = Git({})
        def api(path, payload=None):
            if path == "graphql":
                return {"errors": [{"message": "unavailable"}]}
            return git.api(path)
        receipt = []
        with patch.object(pub, "api", side_effect=api):
            self.assertEqual(pub.snapshot("owner/repo", receipt), (git.head, None, None))
        self.assertEqual(receipt, [])


if __name__ == "__main__":
    unittest.main()

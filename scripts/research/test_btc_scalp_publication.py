import json
import unittest
from unittest.mock import patch

import btc_scalp_paper as scalp


class TimeoutPublicationTests(unittest.TestCase):
    def test_existing_cohort_uses_frozen_start_and_completed_bar_close(self):
        minute = scalp.M
        report = scalp.report({}, minute)
        pair = report["timeoutComparison"]
        self.assertEqual(pair["paired"]["evidence"], "insufficient_evidence")
        trade = dict(at=minute, side=1, entry=100, exitBar=2*minute,
                     exit=101, pnl=0.25, reason="target")
        for arm in pair["arms"].values():
            arm.update(trades=[dict(trade)], closed=1)
        pair["arms"]["20"]["trades"][0]["pnl"] = 0.5
        del pair["paired"]  # An existing journal predating publication of paired evidence.
        bars = {t: (100,100,100,100,1) for t in range(-20*minute,4*minute,minute)}
        with patch.object(scalp, "candles", return_value=bars):
            report = scalp.report(report, 3*minute-1)
            early = report["timeoutComparison"]["paired"]
            self.assertEqual(early["window"]["end"], "1970-01-01T00:02:00Z")
            self.assertEqual(early["paired_count"], 0)
            report = scalp.report(report, 3*minute+55000)
        result = report["timeoutComparison"]["paired"]
        self.assertEqual(result["window"], dict(start="1970-01-01T00:01:00Z",
                                                end="1970-01-01T00:03:00Z", inclusive=True))
        self.assertEqual(result["paired_count"], 1)
        self.assertEqual(result["difference_20_minus_10_usdt"], 0.25)
        self.assertEqual(result["evidence"], "paired")
        restored = scalp.report(json.loads(json.dumps(report)), 3*minute+59000)
        self.assertEqual(restored["timeoutComparison"]["paired"], result)


if __name__ == "__main__":
    unittest.main()

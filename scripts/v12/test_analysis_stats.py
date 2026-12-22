import json
import unittest

from analysis_stats import evaluate, forward


def trade(start, end, net, regime="up"):
    return dict(entry_time=start, exit_time=end, net=net, regime=regime)


class Stats(unittest.TestCase):
    def test_drawdown(self):
        self.assertIsNone(evaluate([])["mc_p95_dd"])
        self.assertEqual(evaluate([trade(1, 2, -10)])["mc_p95_dd"], .01)
        rows = [trade(1, 2, 1), trade(2, 3, 10), trade(3, 4, -10, "down")]
        result = evaluate(rows)
        self.assertEqual(result["regimes"]["up"], dict(net=11, count=2))
        self.assertEqual(result, evaluate(rows[::-1]))
        json.dumps(result, allow_nan=False)
        with self.assertRaises(ValueError):
            evaluate([trade(1, 2, float("nan"))])

    def test_causal_folds(self):
        results = {"B": [trade(0, 40, 4), trade(45, 54, 100), trade(60, 70, 5)],
                   "A": [trade(0, 50, 5), trade(50, 60, -3), trade(60, 69, 200)]}
        report = forward(results, 0, 100)
        self.assertEqual([x["variant"] for x in report["folds"]], ["A", "B", "A", "A", "A"])
        self.assertEqual((report["count"], report["net"]), (2, 2))
        self.assertEqual(report["folds"][1]["train_net"], 104)
        results["A"][-1]["net"] = -200
        self.assertEqual(forward(results, 0, 100)["folds"][:2], report["folds"][:2])

    def test_boundaries(self):
        report = forward({"Z": [trade(-1, 50, 10), trade(59, 61, 10), trade(99, 101, 5)]},
                         0, 100)
        self.assertIsNone(report["folds"][0]["variant"])
        self.assertEqual(report["count"], 0)
        with self.assertRaises(ValueError):
            forward({"Z": [trade(11, 10, 4)]}, 0, 100)

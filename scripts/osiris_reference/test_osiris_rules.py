import json
import math
import os
import unittest

from osiris_rules import evaluate

HERE = os.path.dirname(os.path.abspath(__file__))
T = 1769817600000  # 2026-01-31T00:00:00Z, synthetisch


def _load():
    # JSON kennt kein NaN/Inf: Platzhalter-Fälle werden unten gesondert getestet.
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as fh:
        return json.load(fh)


class OsirisRules(unittest.TestCase):
    def test_cases(self):
        for c in _load():
            for rule, exp in c["expected"].items():
                with self.subTest(case=c["name"], rule=rule):
                    self.assertIs(evaluate(rule, c["metrics"], c["now_ms"]), exp)

    def test_nonfinite(self):
        for bad in (math.nan, math.inf, -math.inf):
            m = {"volsurge": {"timestamp": T, "SCORE": bad},
                 "trades": {"timestamp": T, "FLOW": 1}}
            self.assertIsNone(evaluate("OS01", m, T))
            m = {"volsurge": {"timestamp": T, "SCORE": 2},
                 "trades": {"timestamp": T, "FLOW": bad}}
            self.assertIsNone(evaluate("OS01", m, T))
            m = {"volsurge": {"timestamp": bad, "SCORE": 2},
                 "trades": {"timestamp": T, "FLOW": 1}}
            self.assertIsNone(evaluate("OS01", m, T))
        self.assertIsNone(evaluate("OS01", {}, math.nan))

    def test_cases_2026_only(self):
        for c in _load():
            self.assertTrue(1767225600000 <= c["now_ms"] < 1798761600000, c["name"])


if __name__ == "__main__":
    unittest.main()

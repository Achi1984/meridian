import unittest

import risk


class RiskTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(equity=1000, day_start=1000, week_start=1000,
                          peak=1000, open_risk=0, group_risk={}, stopped=False)
        self.order = dict(action="entry", group="alts", risk=5)

    def test_exit_even_on_stop_or_corrupt_state(self):
        for state in (None, {}, {"stopped": True}):
            self.assertEqual(risk.allow(state, {"action": "exit"}), (True, "exit"))
            self.assertFalse(risk.allow(state, self.order)[0])

    def test_entry_boundary(self):
        self.assertTrue(risk.allow(self.state, self.order)[0])
        for amount in (5.00001, 0, -1, True, None, "1", float("inf"), float("nan")):
            self.assertFalse(risk.allow(self.state, dict(self.order, risk=amount))[0])
        for key in self.state:
            state = self.state.copy()
            del state[key]
            self.assertFalse(risk.allow(state, self.order)[0])
        self.assertFalse(risk.allow(self.state, {"action": "close"})[0])

    def test_drawdown_boundaries(self):
        for value, reason in [(970, "daily_loss"), (940, "weekly_loss"), (900, "drawdown")]:
            state = dict(self.state, equity=value, day_start=1000 if value == 970 else value,
                         week_start=1000 if value >= 940 else value)
            order = dict(self.order, risk=1)
            self.assertEqual(risk.allow(state, order), (False, reason))
            self.assertTrue(risk.allow(dict(state, equity=value + .01), order)[0])

    def test_open_risk(self):
        for alts, other, reason in [(10, 10, "accepted"), (10.01, 9.99, "group_risk"),
                                    (10, 10.01, "portfolio_risk"), (-1, 5, "inconsistent_risk")]:
            state = dict(self.state, open_risk=round(alts + other, 2),
                         group_risk={"alts": alts, "other": other})
            self.assertEqual(risk.allow(state, self.order), (reason == "accepted", reason))
            self.assertEqual(state["group_risk"]["alts"], alts)
        self.assertFalse(risk.allow(dict(self.state, open_risk=1), self.order)[0])

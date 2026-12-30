import datetime as dt
import math
import unittest

import month_end_flow as m

D = dt.date


def prices(end, drift=lambda i: (0.001 * math.sin(i), 0.0005 * math.cos(i), 0.0004)):
    px, lvl, day, i = {s: {} for s in m.SYMBOLS}, [100.0] * 3, D(2026, 1, 2), 0
    while day <= end:
        for k, s in enumerate(m.SYMBOLS):
            o = lvl[k]
            lvl[k] *= 1 + drift(i)[k]
            px[s][day] = (o, lvl[k], lvl[k])
        day, i = m.next_session(day), i + 1
    return px


def after_close(day):
    return dt.datetime.combine(day, dt.time(22, 0), m.NY)


class MonthEndFlow(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(m.next_session(D(2027, 1, 15)), D(2027, 1, 19))  # MLK
        self.assertEqual(m.sessions_left(D(2027, 1, 25)), 4)              # first of the last five
        self.assertEqual(m.sessions_left(D(2027, 1, 22)), 5)              # TLT is bought at this close
        self.assertEqual(m.sessions_left(D(2027, 1, 29)), 0)
        with self.assertRaises(SystemExit):
            m.is_session(D(2031, 1, 2))

    def test_target_directions(self):
        rows = [{"day": D(2027, 1, 20 + i), "th": 0.015, "ca": 0.01} for i in range(3)]
        self.assertEqual(m.target(rows, 2, D(2027, 1, 25), 4), {"reb": -1.0, "tlt": 1})  # stocks ran: short them
        self.assertEqual(m.target(rows, 2, D(2027, 1, 25), 7), {"reb": -0.5, "tlt": 0})
        rows = [{"day": D(2027, 1, 25 + i), "th": 0.0, "ca": 0.01 if i == 0 else -0.01} for i in range(5)]
        self.assertEqual(m.target(rows, 4, D(2027, 2, 1), 18), {"reb": 0.5, "tlt": 0})  # reversal, signal of -4 days

    def test_unfinished_session_is_ignored(self):
        t = int(dt.datetime(2027, 1, 5, 9, 30, tzinfo=m.NY).timestamp())
        raw = {"chart": {"result": [{"timestamp": [t], "indicators": {
            "quote": [{"open": [1.0], "close": [1.0]}], "adjclose": [{"adjclose": [1.0]}]}}]}}
        self.assertEqual(m.parse(raw, dt.datetime(2027, 1, 5, 15, 0, tzinfo=m.NY)), {})
        self.assertEqual(len(m.parse(raw, dt.datetime(2027, 1, 5, 17, 0, tzinfo=m.NY))), 1)

    def test_no_decision_before_start(self):
        st = m.run(None, prices(D(2026, 12, 30)), after_close(D(2026, 12, 30)))
        self.assertEqual(st["decisions"], {})
        self.assertIsNone(st["next"])

    def test_forward_run_and_scoring(self):
        state, day = None, D(2027, 1, 4)
        while day <= D(2027, 3, 1):
            state = m.run(state, prices(day), after_close(day))
            day = m.next_session(day)
        self.assertEqual(state["missed"], [])
        self.assertEqual(state["revisions"], [])
        self.assertEqual(min(state["booked"]["scored"]), "2027-02-02")
        self.assertEqual(state["scored"]["days"], 19)
        held = [k for k, v in state["decisions"].items() if v["tlt"]]
        self.assertEqual(held[:5], ["2027-01-25", "2027-01-26", "2027-01-27", "2027-01-28", "2027-01-29"])
        for k, v in state["decisions"].items():
            self.assertLess(dt.datetime.fromisoformat(v["decidedAt"]), dt.datetime.combine(D.fromisoformat(k), dt.time(9, 30), m.NY))

    def test_stored_decision_wins_over_revised_data(self):
        day = D(2027, 1, 4)
        st = m.run(None, prices(day), after_close(day))
        before = dict(st["decisions"]["2027-01-05"])
        st = m.run(st, prices(day, lambda i: (0.004, -0.004, 0.0)), after_close(day))
        self.assertEqual(st["decisions"]["2027-01-05"], before)
        self.assertEqual(len(st["revisions"]), 1)

    def test_booked_days_survive_price_revisions(self):
        state, day = None, D(2027, 1, 4)
        while day <= D(2027, 2, 4):
            state = m.run(state, prices(day), after_close(day))
            day = m.next_session(day)
        before, px = dict(state["booked"]["scored"]["2027-02-03"]), prices(day)
        o, c, a = px["SPY"][D(2027, 2, 3)]
        px["SPY"][D(2027, 2, 3)] = (o, c * 1.02, a * 1.02)
        state = m.run(state, px, after_close(day))
        self.assertEqual(state["booked"]["scored"]["2027-02-03"], before)
        self.assertIn("2027-02-03", [x.get("booked") for x in state["revisions"]])

    def test_truncated_history_stops(self):
        with self.assertRaises(SystemExit):
            m.check_history(prices(D(2027, 1, 4)))

    def test_missed_run_means_flat(self):
        st = m.run(None, prices(D(2027, 1, 4)), after_close(D(2027, 1, 4)))
        st = m.run(st, prices(D(2027, 1, 6)), after_close(D(2027, 1, 6)))
        self.assertEqual(st["missed"], ["2027-01-06"])
        self.assertNotIn("2027-01-06", st["decisions"])

    def test_late_run_does_not_decide(self):
        st = m.run(None, prices(D(2027, 1, 4)), dt.datetime(2027, 1, 5, 11, 0, tzinfo=m.NY))
        self.assertEqual(st["decisions"], {})
        self.assertEqual(st["missed"], ["2027-01-05"])

    def test_stale_or_gapped_data_stops(self):
        with self.assertRaises(SystemExit):
            m.run(None, prices(D(2027, 1, 4)), after_close(D(2027, 1, 6)))
        px = prices(D(2027, 1, 6))
        del px["TLT"][D(2027, 1, 5)]
        with self.assertRaises(SystemExit):
            m.run(None, px, after_close(D(2027, 1, 6)))

    def test_calendar_covers_the_evaluation(self):
        self.assertEqual(m.sessions_left(D(2028, 12, 1)), 19)
        self.assertEqual(m.next_session(D(2029, 1, 31)), D(2029, 2, 1))

    def test_locked_from_2027_without_bound_release(self):
        now, rules = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc), b"rules"
        ok = {"strategy": m.ID, "approved": True, "evidence": "url", "reviewer": "x",
              "rulesSha256": m.hashlib.sha256(rules).hexdigest()}
        self.assertTrue(m.authorized(now, ok, rules))
        self.assertFalse(m.authorized(now, ok, b"changed rules"))
        for key, bad in (("approved", False), ("approved", "true"), ("evidence", ""), ("reviewer", ""), ("strategy", "x")):
            self.assertFalse(m.authorized(now, dict(ok, **{key: bad}), rules))
        self.assertFalse(m.authorized(now, {}, rules))

    def test_abort_flattens_and_stays(self):
        def jump(i):
            return (0.10, 0.0, 0.0) if i > 270 else (0.001 * math.sin(i), 0.0, 0.0)
        state, day = None, D(2027, 1, 4)
        while day <= D(2027, 3, 1):
            state = m.run(state, prices(day, jump), after_close(day))
            day = m.next_session(day)
        self.assertIsNotNone(state["abortedAt"])
        after = [v for v in state["decisions"].values() if v["signalDay"] >= state["abortedAt"]]
        self.assertTrue(after)
        self.assertTrue(all(v["reb"] == 0 and v["tlt"] == 0 for v in after))
        self.assertEqual(state["booked"]["scored"]["2027-03-01"]["rebA"], 0)

    def test_booking_costs(self):
        z = dict.fromkeys([s + x for s in m.SYMBOLS for x in ("", "_id", "_on")], 0.0)
        rows = [dict(z, day=D(2027, 2, d)) for d in (22, 23, 24)]
        res = m.book(rows, {"2027-02-22": {"reb": 0.5, "tlt": 1}, "2027-02-23": {"reb": -0.5, "tlt": 1},
                            "exit:2027-02-23": True}, "2027-02-01")
        self.assertAlmostEqual(res[0]["rebA"], -0.0001)
        self.assertAlmostEqual(res[1]["rebA"], -0.0002)
        self.assertAlmostEqual(res[0]["tlt"], -0.0002 - 0.04 / 252)
        self.assertAlmostEqual(res[1]["tlt"], -0.0002 - 0.04 / 252)
        self.assertEqual(res[2]["tlt"], 0)
        res = m.book(rows, {"2027-02-22": {"reb": 0, "tlt": 1}}, "2027-02-01")  # early exit is charged once
        self.assertAlmostEqual(res[1]["tlt"], -0.0002)
        self.assertEqual(res[2]["tlt"], 0)


if __name__ == "__main__":
    unittest.main()

import datetime as dt
import math
import unittest
from calendar import monthcalendar

import month_end_flow as m

D = dt.date


def independent_sessions():
    """Reference calendar from weekday rules, Good Fridays and extraordinary closures."""
    holidays = {D(2004, 6, 11), D(2007, 1, 2), D(2012, 10, 29), D(2012, 10, 30),
                D(2018, 12, 5), D(2025, 1, 9)}
    fridays = ("03-29 04-18 04-09 03-25 04-14 04-06 03-21 04-10 04-02 04-22 04-06 03-29 04-18 04-03 "
               "03-25 04-14 03-30 04-19 04-10 04-02 04-15 04-07 03-29 04-18 04-03 03-26 04-14 03-30")
    for y, gf in enumerate(fridays.split(), 2002):
        holidays.add(D.fromisoformat(f"{y}-{gf}"))
        for month, wd, nth in ((1, 0, 3), (2, 0, 3), (5, 0, 0), (9, 0, 1), (11, 3, 4)):
            days = [week[wd] for week in monthcalendar(y, month) if week[wd]]
            holidays.add(D(y, month, days[nth - 1]))
        for month, day in [(1, 1), (7, 4), (12, 25)] + ([(6, 19)] if y >= 2022 else []):
            date = D(y, month, day)
            # A Saturday New Year does not close the preceding December 31.
            shift = {5: -1 if month != 1 else 0, 6: 1}.get(date.weekday(), 0)
            holidays.add(date + dt.timedelta(days=shift))
    result, day = [], D(2002, 7, 30)
    while day.year < 2030:
        if day.weekday() < 5 and day not in holidays:
            result.append(day)
        day += dt.timedelta(days=1)
    return result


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
    def test_calendar_and_target_against_independent_reference(self):
        days = independent_sessions()
        recent = [day for day in days if day.year >= 2026]
        self.assertEqual(len(recent), 1004)
        self.assertEqual(sum(D(2027, 2, 1) < day <= D(2029, 1, 31) for day in recent), 503)
        for day, nxt in zip(recent, recent[1:]):
            self.assertEqual(m.next_session(day), nxt)
        rows = [dict(day=d, th=0.005 * (k % 11 - 5), ca=(k % 3 - 1) * 0.001) for k, d in enumerate(recent)]
        for j, d in enumerate(recent):
            month = [x for x in recent if (x.year, x.month) == (d.year, d.month)]
            self.assertEqual(m.sessions_left(d), len(month) - month.index(d) - 1)
            if d.year == 2026:
                continue
            actual = m.target(rows, j - 1, d, m.sessions_left(d))
            tail = d in month[-5:]
            calendar = (j - 5) % 3 - 1 if d == month[0] else 1 - (j - 1) % 3 if tail else 0
            threshold = sorted([-1, (5 - (j - 1) % 11) / 3, 1])[1]
            self.assertAlmostEqual(actual["reb"], (threshold + calendar) / 2)
            self.assertEqual(actual["tlt"], int(tail))

    def test_date_substitution_and_missing_first_date(self):
        history = {d: (100, 100, 100) for d in independent_sessions() if d <= D(2026, 1, 2)}
        px = {s: dict(history) for s in m.SYMBOLS}
        m.check_history(px)
        for s in m.SYMBOLS:
            px[s][D(2025, 1, 9)] = px[s].pop(D(2025, 1, 10))
        with self.assertRaises(SystemExit):
            m.check_history(px)
        px = prices(D(2027, 1, 4))
        del px["IEF"][D(2026, 1, 2)]
        with self.assertRaises(SystemExit):
            m.build(px)

    def test_reject_bad_chart_rows(self):
        t = int(dt.datetime(2027, 1, 5, 9, 30, tzinfo=m.NY).timestamp())
        now = after_close(D(2027, 1, 5))
        def chart(times, values, symbol="IEF"):
            return {"chart": {"result": [{"timestamp": times, "meta": {"symbol": symbol}, "indicators": {
                "quote": [{"open": values, "close": values}], "adjclose": [{"adjclose": values}]}}]}}
        for v in (0, -0.5, None, "1", True, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                m.parse(chart([t], [v]), now, "IEF")
        for raw in (chart([t], [1, 2]), chart([t], [1], "TLT"), chart([t, t], [1, 2]),
                    chart([t, t - 86400], [1, 2]), chart([t + 86400], [1]), chart([t - 2*86400], [1])):
            with self.assertRaises(ValueError):
                m.parse(raw, now, "IEF")

    def test_book_against_cash_flows(self):
        # 1.5% overnight spread, -1.0% intraday spread, 0.52% close-to-close spread.
        rows = [dict(day=D(2027, 2, d), SPY=0.0201, IEF=0.0149, SPY_on=0.010, IEF_on=-0.005,
                     SPY_id=0.010, IEF_id=0.020, TLT=0.003) for d in (24, 25, 26)]
        targets = {"2027-02-24": {"reb": 0.75, "tlt": 1}, "2027-02-25": {"reb": -0.25, "tlt": 1}}
        booked = m.book(rows, targets, m.SCORE_START)
        for actual, (a, b, t) in zip(booked, [
            (0.00375, -0.00765, 0.0028 - 0.04 / 252),
            (-0.0015, 0.01355, 0.003 - 0.04 / 252),
            (-0.00005, -0.0038, -0.0002)
        ], strict=True):
            self.assertAlmostEqual(actual["rebA"], a)
            self.assertAlmostEqual(actual["rebB"], b)
            self.assertAlmostEqual(actual["tlt"], t)

    def test_exact_abort_at_first_close_not_display_rounding(self):
        peak = dict(day="2027-02-02", rebA=0.1, rebB=-0.25, tlt=0.0)
        fall = dict(day="2027-02-03", rebA=-0.10, rebB=0.0, tlt=-0.049996)
        self.assertEqual(m.stats([peak, fall])["A"]["maxDrawdownPct"], -15.0)
        self.assertIsNone(m.first_breach([peak, fall]))
        for t in (-0.05, -0.050001):
            self.assertEqual(m.first_breach([peak, dict(fall, tlt=t), dict(peak, day="2027-02-04")]), fall["day"])

    def test_damaged_saved_state_cannot_reconstruct_past(self):
        day = D(2027, 2, 2)
        px, now = prices(day), after_close(day)
        st = m.run(None, px, now)
        del st["booked"]["scored"][day.isoformat()]
        with self.assertRaises(SystemExit):
            m.run(st, px, now)
        st = m.run(None, px, now)
        st["decisions"]["2027-02-03"]["decidedAt"] = "2027-02-03T14:30:00+00:00"
        with self.assertRaises(SystemExit):
            m.run(st, px, now)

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

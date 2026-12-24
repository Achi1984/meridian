import datetime as dt
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from guard import check

NOW = dt.datetime(2026, 12, 25, 4, 7, tzinfo=dt.timezone.utc)
BAL = {"balance": 102192.09}


def gold(q, start="2026-12-24T10:01:00Z", price=3644.98, **extra):
    return dict(symbol="XAU/USD", side="short", quantity=q, entryPrice=price, openedAt=start, **extra)


def d2(q, stop=52000, symbol="BTC/USDT"):
    return dict(symbol=symbol, side="short", quantity=q, entryPrice=50000, stopLoss=stop)


def run(opened=(), closed=(), fut=(), balance=BAL, cursor=None):
    return check({"positions": list(opened)}, {"trades": list(closed), "nextCursor": cursor},
                 {"data": {"positions": list(fut)}}, balance, NOW)


class Guard(unittest.TestCase):
    def test_allowed_and_first_step_above(self):
        self.assertEqual(run([gold(10)])["alarms"], [])
        self.assertEqual(len(run([gold(11)])["alarms"]), 1)

    def test_real_oversized_entry(self):
        # cubrik history: 77 + 33 units opened 21.12., before the rule
        old = "2026-12-21T09:05:07.028Z"
        rest = gold(77, old)
        part = gold(33, old, closedAt="2026-12-22T05:02:31Z")
        r = run([rest], [part])
        self.assertEqual(r["alarms"], [])
        self.assertIn("400.948", r["notes"][0])
        # same size after the rule is an alarm
        r = run([gold(77)], [gold(33, closedAt="2026-12-24T12:00:00Z")])
        self.assertIn("400.948", r["alarms"][0])

    def test_partial_close_does_not_hide_size(self):
        r = run([gold(8)], [gold(4, closedAt="2026-12-24T12:00:00Z")])
        self.assertEqual(len(r["alarms"]), 1)

    def test_closed_between_runs_is_found_then_expires(self):
        self.assertEqual(len(run(closed=[gold(110, closedAt="2026-12-24T15:00:00Z")])["alarms"]), 1)
        self.assertEqual(run(closed=[gold(110, closedAt="2026-12-23T23:00:00Z",
                                          start="2026-12-23T21:00:00Z")])["alarms"], [])

    def test_smaller_balance_lowers_cap(self):
        self.assertEqual(len(run([gold(10)], balance={"balance": 80000})["alarms"]), 1)

    def test_adding_is_reported(self):
        r = run([gold(5), gold(5, "2026-12-24T11:01:00Z")])
        self.assertEqual(len(r["alarms"]), 1)

    def test_overlap_is_found_after_both_closed(self):
        a = gold(5, "2026-12-24T10:00:00Z", closedAt="2026-12-24T12:00:00Z")
        b = gold(5, "2026-12-24T11:00:00Z", closedAt="2026-12-24T13:00:00Z")
        c = gold(5, "2026-12-24T12:00:00Z", closedAt="2026-12-24T13:00:00Z")
        self.assertEqual(len(run(closed=[a, b])["alarms"]), 1)
        self.assertEqual(run(closed=[a, c])["alarms"], [])

    def test_new_entry_beside_old_position(self):
        r = run([gold(77, "2026-12-21T09:05:07Z"), gold(5)])
        self.assertEqual(len(r["alarms"]), 1)
        self.assertIn("aufgestockt", r["alarms"][0])

    def test_missing_symbol_raises(self):
        bad = gold(110)
        del bad["symbol"]
        for kw in ({"opened": [bad]}, {"fut": [bad]}, {"closed": [bad]}):
            with self.assertRaises(ValueError):
                run(**kw)

    def test_d2_risk(self):
        self.assertEqual(run(fut=[d2(.3)])["alarms"], [])
        self.assertEqual(len(run(fut=[d2(3)])["alarms"]), 1)
        self.assertEqual(len(run(fut=[d2(.3, None)])["alarms"]), 1)

    def test_mt_is_left_to_existing_check(self):
        self.assertEqual(run(fut=[d2(99, None, "BTC/USDC")])["checked"], 0)

    def test_bad_data_raises(self):
        for q in (None, 0, -1, float("nan"), "10", True):
            with self.assertRaises(ValueError):
                run([gold(q)])
        with self.assertRaises(ValueError):
            run(cursor="more")
        with self.assertRaises(ValueError):
            run(balance={})

    def test_cli_reports_unreadable_input_as_alarm(self):
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t, "x.json")
            f.write_text("{}")
            cmd = [sys.executable, str(pathlib.Path(__file__).with_name("guard.py"))]
            for n in ("cfd-open", "cfd-closed", "fut-open", "balance"):
                cmd += ["--" + n, str(f)]
            out = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(len(out["alarms"]), 1)


if __name__ == "__main__":
    unittest.main()

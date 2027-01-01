import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ts41_reference as r

U = timezone.utc


def pos(side=1, entry="100", exit_="110", qty="2", rate="0.0001", mark="100", k=0):
    _, e, x = r.week_bounds(k)
    slots = r.funding_slots(e, x)
    # zusätzlich Eintrittsslot, der nicht zählen darf (Rate 1 als Falle)
    rates = {s: D(rate) for s in slots}
    rates[e] = D("1")
    marks = {s: D(mark) for s in slots}
    marks[e] = D(mark)
    return r.Position(side, D(qty), D(entry), D(exit_), marks, rates)


class T(unittest.TestCase):
    def test_calendar(self):
        s, e, x = r.week_bounds(0)
        self.assertEqual(s, datetime(2024, 1, 1, tzinfo=U))
        self.assertEqual(s.weekday(), 0)
        self.assertEqual(e, datetime(2024, 1, 2, tzinfo=U))
        self.assertEqual(e.weekday(), 1)
        self.assertEqual(x, datetime(2024, 1, 9, tzinfo=U))
        s52, e52, x52 = r.week_bounds(52)
        self.assertEqual(s52, datetime(2024, 12, 30, tzinfo=U))
        self.assertEqual(x52, datetime(2025, 1, 7, tzinfo=U))
        for k in range(53):
            a, b, c = r.week_bounds(k)
            self.assertEqual((a.weekday(), b.weekday(), c.weekday()), (0, 1, 1))
        with self.assertRaises(ValueError):
            r.week_bounds(53)

    def test_slots_half_open(self):
        _, e, x = r.week_bounds(0)
        sl = r.funding_slots(e, x)
        self.assertEqual(len(sl), 21)
        self.assertNotIn(e, sl)
        self.assertEqual(sl[0], e + timedelta(hours=8))
        self.assertEqual(sl[-1], x)

    def test_slots_off_grid_entry(self):
        e = datetime(2024, 1, 2, 0, 0, 1, tzinfo=U)
        self.assertEqual(r.funding_slots(e, datetime(2024, 1, 3, tzinfo=U))[0],
                         datetime(2024, 1, 2, 8, tzinfo=U))

    def test_normalize(self):
        want = datetime(2024, 1, 2, 8, tzinfo=U)
        for t in [datetime(2024, 1, 2, 8, 0, 3, 999, tzinfo=U),
                  datetime(2024, 1, 2, 10, tzinfo=timezone(timedelta(hours=2))),
                  datetime(2024, 1, 2, 8, 5), "2024-01-02T08:00:00Z",
                  int(want.timestamp()), int(want.timestamp() * 1000)]:
            self.assertEqual(r.normalize_slot(t), want)
        self.assertEqual(r.normalize_slot("2024-01-02T07:59:59Z"), datetime(2024, 1, 2, tzinfo=U))

    def test_long_pnl(self):
        _, e, x = r.week_bounds(0)
        res = r.position_pnl(pos(), e, x, "0.001")
        self.assertEqual(res["price"], D(20))
        self.assertEqual(res["funding"], D("-0.0001") * 2 * 100 * 21)  # -0.42
        self.assertEqual(res["fees"], D("0.001") * (200 + 220))
        self.assertEqual(res["pnl"], D(20) - D("0.42") - D("0.42"))

    def test_short_funding_sign_and_price(self):
        _, e, x = r.week_bounds(0)
        res = r.position_pnl(pos(side=-1), e, x, 0)
        self.assertEqual(res["price"], D(-20))
        self.assertEqual(res["funding"], D("0.42"))

    def test_mark_not_entry_price(self):
        _, e, x = r.week_bounds(0)
        res = r.position_pnl(pos(mark="150"), e, x, 0)
        self.assertEqual(res["funding"], D("-0.0001") * 2 * 150 * 21)

    def test_fees_on_both_legs_even_if_flat(self):
        _, e, x = r.week_bounds(0)
        res = r.position_pnl(pos(exit_="100"), e, x, "0.01")
        self.assertEqual(res["fees"], D("4"))

    def test_slot_normalization_of_inputs(self):
        _, e, x = r.week_bounds(0)
        p = pos()
        shifted = r.Position(p.side, p.qty, p.entry_price, p.exit_price,
                             {s + timedelta(minutes=3): v for s, v in p.marks.items()},
                             {s + timedelta(seconds=7): v for s, v in p.rates.items()})
        self.assertEqual(r.position_pnl(shifted, e, x, 0), r.position_pnl(p, e, x, 0))

    def test_missing_and_duplicate_slot(self):
        _, e, x = r.week_bounds(0)
        p = pos()
        marks = dict(p.marks)
        marks.pop(x)
        with self.assertRaises(ValueError):
            r.position_pnl(r.Position(1, p.qty, p.entry_price, p.exit_price, marks, p.rates), e, x, 0)
        rates = dict(p.rates)
        rates[x + timedelta(minutes=1)] = D(0)
        with self.assertRaises(ValueError):
            r.position_pnl(r.Position(1, p.qty, p.entry_price, p.exit_price, p.marks, rates), e, x, 0)

    def test_four_positions_and_53_weeks(self):
        with self.assertRaises(ValueError):
            r.week_pnl(0, [pos()] * 3, 0)
        w = r.week_pnl(0, [pos(), pos(side=-1), pos(), pos(side=-1)], 0)
        self.assertEqual(w["pnl"], 0)
        weeks = [[pos(k=k) for _ in range(4)] for k in range(53)]
        out = r.run(weeks, "0.001")
        self.assertEqual(len(out), 53)
        self.assertEqual(out[0], out[52])
        with self.assertRaises(ValueError):
            r.run(weeks[:52], 0)

    def test_invalid_side(self):
        _, e, x = r.week_bounds(0)
        with self.assertRaises(ValueError):
            r.position_pnl(pos(side=0), e, x, 0)


if __name__ == "__main__":
    unittest.main()

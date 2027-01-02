import sqlite3
import unittest
from unittest.mock import patch

from check import (DATA, WEEK, boundary, calendar, check_window, date,
                   dates, datetime, evaluation, json, marks, np, rows, run,
                   sys, timezone, unique, verify)


class TestCutoff(unittest.TestCase):
    def test_reset(self):
        starts = evaluation(calendar())
        self.assertEqual(starts[::21], [date(2024, 7, 1), date(2025, 7, 7), date(2026, 7, 6)])
        self.assertEqual(len(starts), 63)

    def test_gap(self):
        days = calendar()
        self.assertNotIn(days[26], evaluation(days[:10]+days[11:]))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            unique([1, 1], int)

    def test_late_mark(self):
        with self.assertRaises(ValueError):
            marks(dict(start_mark="2024-06-28", end_mark="2024-07-08"), date(2024, 7, 1))

    def test_current_week(self):
        with self.assertRaises(ValueError):
            dates(dict(week_end="2024-07-07", known_through="2024-07-07", bp="7"))
        x = np.arange(108).reshape(27, 4)
        with self.assertRaises(AssertionError):
            check_window(x[1:], x[:-1])

    def test_sql_edges(self):
        # Independent from both the panel and the Python carry flags.
        db = sqlite3.connect(":memory:")
        db.execute("create table trades(symbol text, a integer, b integer)")
        db.executemany("insert into trades values(?,?,?)",
                       [(r["name"], r["start"], r["end"]) for r in rows("entries.csv")])
        cuts = db.execute("""
            with recursive weeks(d) as (
                select '2024-01-01' union all
                select date(d,'+7 days') from weeks where d < '2026-12-01'
            )
            select d, group_concat(distinct symbol), sum(b=unixepoch(d))
            from weeks join trades on a < unixepoch(d) and b >= unixepoch(d)
            where symbol in ('A120','WLD')
            and strftime('%Y',date(d,'-182 days'))=strftime('%Y',d)
            and date(d,'+7 days') <= strftime('%Y-12-01',d)
            group by d order by d
        """).fetchall()
        db.close()
        self.assertEqual(len(cuts), 32)
        self.assertEqual([(d, s) for d, s, n in cuts if n],
                         [("2025-11-24", "WLD"), ("2026-07-06", "WLD")])

    def test_half_open(self):
        verify()
        sys.path.insert(0, str(DATA))
        import legs330
        for edge in boundary(evaluation(calendar())):
            if edge["exits_at_cut"]:
                d = date.fromisoformat(edge["start"])
                t = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
                # Synthetic tags immediately before, at and after the boundary.
                tags = [(t+i-1, t+i, v, v) for i, v in [(-1, 1), (0, 2), (1, 4)]]
                with patch.object(legs330, "trades", return_value={"WLD": tags}):
                    m = {r["week"]: r for r in legs330.weekly()}
                for field in ("WLD", "WLD3"):
                    self.assertEqual(m[str(d-WEEK)][field], 1)
                    self.assertEqual(m[str(d)][field], 6)

    def test_pinned_replay(self):
        self.assertEqual(json.dumps(run(), indent=2)+"\n", (DATA.parent/"result.json").read_text())

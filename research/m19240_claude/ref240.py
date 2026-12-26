"""Unabhängige Wochenprüfung (M19.211–215), rein synthetisch getestet."""
import unittest
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum


def summarize(rows):
    """rows: Liste (exit_ms UTC, pnl float).

    Rückgabe: (total, negative_week_count, excluding_top5_or_None,
    max_realized_drawdown_pct).
    """
    weeks = defaultdict(list)
    by_ts = defaultdict(list)
    for ms, pnl in rows:
        dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
        iso = dt.isocalendar()
        weeks[(iso[0], iso[1])].append(pnl)
        by_ts[ms].append(pnl)
    sums = [fsum(v) for v in weeks.values()]
    total = fsum(sums)
    negative = sum(1 for s in sums if s < 0)
    ex5 = fsum(sorted(sums, reverse=True)[5:]) if len(sums) > 5 else None
    equity = peak = 1000.0
    max_dd = 0.0
    for ms in sorted(by_ts):
        equity += fsum(by_ts[ms])
        peak = max(peak, equity)
        if peak > 0:
            max_dd = max(max_dd, (peak - equity) / peak * 100)
    return total, negative, ex5, max_dd


def _ms(y, m, d, h=0):
    return int(datetime(y, m, d, h, tzinfo=timezone.utc).timestamp() * 1000)


class SummarizeTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(summarize([]), (0.0, 0, None, 0.0))

    def test_iso_year_boundary(self):
        # 2020-12-31 und 2021-01-03 liegen beide in ISO-Woche 2020-W53
        r = summarize([(_ms(2020, 12, 31), -5.0), (_ms(2021, 1, 3), 2.0)])
        self.assertEqual(r[1], 1)
        self.assertAlmostEqual(r[0], -3.0)

    def test_ex5_needs_more_than_five_weeks(self):
        rows = [(_ms(2025, 1, 6) + i * 7 * 86400000, float(i + 1)) for i in range(5)]
        self.assertIsNone(summarize(rows)[2])
        rows.append((_ms(2025, 1, 6) + 5 * 7 * 86400000, -1.0))
        r = summarize(rows)
        self.assertAlmostEqual(r[2], -1.0)
        self.assertEqual(r[1], 1)

    def test_drawdown_same_timestamp_grouped(self):
        t = _ms(2025, 3, 3)
        # gemeinsam: +100 -100 = 0 -> kein Drawdown
        self.assertEqual(summarize([(t, 100.0), (t, -100.0)])[3], 0.0)
        # getrennt: Peak 1100, Tief 1000 -> 9.0909 %
        r = summarize([(t, 100.0), (t + 1, -100.0)])
        self.assertAlmostEqual(r[3], 100 / 1100 * 100)

    def test_drawdown_from_1000(self):
        r = summarize([(_ms(2025, 3, 3), -250.0), (_ms(2025, 3, 4), 50.0)])
        self.assertAlmostEqual(r[3], 25.0)


if __name__ == "__main__":
    unittest.main()

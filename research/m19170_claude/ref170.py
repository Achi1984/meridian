"""M19.170 Referenz: Wochenrobustheit aus realisierten Verkäufen (nur synthetisch getestet)."""
import unittest
from collections import defaultdict
from datetime import datetime, timezone

CUTOFF_MS = 1798758000000  # 2027-01-01 00:00 Wien
START_EQUITY = 1000.0
TOP_WEEKS = 5


def metrics(trades):
    """trades: Liste (exit_ms, pnl_usdt). Rückgabe (net, ex5, dd_pct).

    ex5: net minus Summe der 5 besten ISO-UTC-Wochen; None bei <=5 aktiven Wochen.
    dd_pct: maximaler Drawdown in Prozent des Höchststands, Start 1000,
    zeitgleiche Verkäufe aggregiert.
    """
    weeks = defaultdict(float)
    by_time = defaultdict(float)
    for exit_ms, pnl in trades:
        if exit_ms >= CUTOFF_MS:
            raise ValueError(f"exit_ms {exit_ms} >= {CUTOFF_MS}: 2027-Daten nicht zulässig")
        if exit_ms < 0:
            raise ValueError(f"exit_ms {exit_ms} negativ")
        d = datetime.fromtimestamp(exit_ms // 1000, tz=timezone.utc)
        iso = d.isocalendar()
        weeks[(iso[0], iso[1])] += pnl
        by_time[exit_ms] += pnl
    net = sum(by_time.values())
    ex5 = None
    if len(weeks) > TOP_WEEKS:
        ex5 = net - sum(sorted(weeks.values(), reverse=True)[:TOP_WEEKS])
    equity = peak = START_EQUITY
    dd = 0.0
    for t in sorted(by_time):
        equity += by_time[t]
        peak = max(peak, equity)
        if peak > 0:
            dd = max(dd, (peak - equity) / peak * 100)
    return net, ex5, dd


WEEK = 7 * 24 * 3600 * 1000
BASE = 1767225600000  # 2026-01-01 00:00 UTC (Donnerstag, ISO-Woche 1)


class MetricsTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(metrics([]), (0, None, 0.0))

    def test_five_weeks_none(self):
        t = [(BASE + i * WEEK, 10.0) for i in range(5)]
        net, ex5, _ = metrics(t)
        self.assertEqual(net, 50.0)
        self.assertIsNone(ex5)

    def test_six_weeks_ex5(self):
        t = [(BASE + i * WEEK, p) for i, p in enumerate([10, 20, 30, 40, 50, -7])]
        net, ex5, _ = metrics(t)
        self.assertEqual(net, 143)
        self.assertEqual(ex5, -7)

    def test_same_week_aggregated(self):
        t = [(BASE + i * WEEK + k * 1000, 1.0) for i in range(6) for k in range(3)]
        net, ex5, _ = metrics(t)
        self.assertEqual(net, 18)
        self.assertEqual(ex5, 3)

    def test_iso_week_boundary(self):
        # Sonntag 23:59:59 UTC und Montag 00:00 UTC liegen in verschiedenen Wochen
        monday = 1767571200000  # 2026-01-05 00:00 UTC
        t = [(monday - 1000, 1.0), (monday, 1.0)] + [(monday + i * WEEK, 1.0) for i in range(1, 5)]
        net, ex5, _ = metrics(t)
        self.assertEqual(net, 6)
        self.assertEqual(ex5, 1.0 + 0)  # 6 Wochen, 5 beste (je 1) entfernt, Rest 1

    def test_drawdown(self):
        t = [(1000, 100.0), (2000, -220.0), (3000, 50.0)]
        _, _, dd = metrics(t)
        self.assertAlmostEqual(dd, 220 / 1100 * 100)

    def test_simultaneous_aggregated(self):
        # Zeitgleich +100 und -150 -> netto -50, kein Zwischenhoch
        _, _, dd = metrics([(1000, 100.0), (1000, -150.0)])
        self.assertAlmostEqual(dd, 5.0)
        _, _, dd2 = metrics([(1000, -150.0), (1000, 100.0)])
        self.assertAlmostEqual(dd2, 5.0)

    def test_guard(self):
        metrics([(CUTOFF_MS - 1, 1.0)])
        with self.assertRaises(ValueError):
            metrics([(CUTOFF_MS, 1.0)])


if __name__ == "__main__":
    unittest.main()

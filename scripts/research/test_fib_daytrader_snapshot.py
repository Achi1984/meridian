import unittest
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fib_daytrader_snapshot import build_report, render


REVISION = "3326791b6aca76117cf207e934edc2bb3ce8e850"
VIENNA = ZoneInfo("Europe/Vienna")


def millis(local_time):
    return int(datetime.fromisoformat(local_time).replace(tzinfo=VIENNA).timestamp() * 1000)


def snapshot(fib_trades=None, trades=None, position=None, closed_count=None):
    fib = {"asOf": millis("2026-12-04T00:00:00"), "demo": fib_trades or []}
    bot = {"trades": trades or [], "closedCount": closed_count}
    if position is not None:
        bot["position"] = position
    radar = {"asOf": fib["asOf"], "marketTrend": {"closedAt": fib["asOf"], "daytrader": bot}}
    return build_report(fib, radar, REVISION)


def closed_trade(fills, remaining=0):
    return {"remaining": remaining, "fills": fills}


def fill(at, fraction, pnl):
    row = {"at": at, "fraction": fraction}
    if pnl is not ...:
        row["pnlBeforeFundingUSDT"] = pnl
    return row


class FibDaytraderSnapshotTests(unittest.TestCase):
    def test_timezone_midnight_and_open_remaining_position(self):
        before_midnight = millis("2026-12-02T23:59:59")
        after_midnight = millis("2026-12-03T00:00:00")
        fib = [{
            "frame": "15m", "state": "closed", "exitFillAt": before_midnight,
            "demoNetUSDC": "0", "fundingUSDC": "0",
        }, {
            "frame": "15m", "state": "closed", "exitFillAt": after_midnight,
            "demoNetUSDC": "1.25", "fundingUSDC": "0",
        }]
        trade = closed_trade([fill(before_midnight, .4, "1"), fill(after_midnight, .6, "2")])
        open_position = {"remaining": .6, "fills": [fill(after_midnight, .4, ".5")]}
        result = snapshot(fib, [trade], open_position, closed_count=1)

        self.assertEqual(result["fib"]["daily"]["2026-12-02"]["net"], Decimal("0"))
        self.assertEqual(result["fib"]["daily"]["2026-12-03"]["net"], Decimal("1.25"))
        self.assertEqual(result["daytrader"]["daily"]["2026-12-02"]["exitFills"], 1)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["exitFills"], 2)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-02"]["net"], Decimal("1"))
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["net"], Decimal("2.5"))
        self.assertEqual(result["daytrader"]["daily"]["2026-12-02"]["completeTrades"], 0)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["completeTrades"], 1)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-02"]["partialFills"], 1)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["partialFills"], 2)
        self.assertEqual(result["daytrader"]["coverage"]["openPositionRemainingFraction"], "0.6")

    def test_missing_values_are_not_zero_and_explicit_zero_is_preserved(self):
        fib = [
            {"frame": "15m", "state": "closed", "exitFillAt": millis("2026-12-03T10:00:00"),
             "demoNetUSDC": "0", "fundingUSDC": "0"},
            {"frame": "15m", "state": "closed", "exitFillAt": millis("2026-12-03T11:00:00"),
             "demoNetUSDC": "0"},
        ]
        trades = [closed_trade([
            fill(millis("2026-12-03T12:00:00"), 1, "0"),
            fill(millis("2026-12-03T13:00:00"), 1, ...),
        ])]
        result = snapshot(fib, trades, closed_count=1)
        fib_day = result["fib"]["daily"]["2026-12-03"]
        daytrader_day = result["daytrader"]["daily"]["2026-12-03"]

        self.assertEqual(fib_day["net"], Decimal("0"))
        self.assertEqual(fib_day["unknownNet"], 1)
        self.assertEqual(daytrader_day["net"], Decimal("0"))
        self.assertEqual(daytrader_day["unknownNet"], 1)
        self.assertFalse(result["fib"]["coverage"]["daysWithoutRowsAreZero"])
        self.assertFalse(result["daytrader"]["coverage"]["daysWithoutRowsAreZero"])
        self.assertIn("Tage ohne Journaleintrag sind nicht als Nullergebnis belegt", render(result))

    def test_bounded_daytrader_journal_reports_detected_truncation(self):
        trades = [closed_trade([fill(millis("2026-12-03T12:00:00"), 1, "1")])]
        result = snapshot(trades=trades, closed_count=101)
        self.assertTrue(result["daytrader"]["coverage"]["journalTruncated"])
        self.assertEqual(result["daytrader"]["coverage"]["lifetimeClosedTrades"], 101)
        self.assertEqual(result["daytrader"]["coverage"]["retainedClosedTrades"], 1)

    def test_reference_snapshot_daily_totals_and_full_trade_frequency(self):
        close = millis("2026-12-03T12:00:00")
        fib = [{
            "frame": "15m", "state": "closed", "exitFillAt": close,
            "demoNetUSDC": "0.2863630099414038", "fundingUSDC": "0.0017686749414038",
        }]
        fills = [
            fill(close, .4, "0.37399663509601616"),
            fill(close, .6, "-0.0766520111048798"),
            fill(close, .4, "0.7100706093846231"),
            fill(close, .3, "0.6213434092914101"),
            fill(close, .3, "1.211558366762656"),
        ]
        result = snapshot(fib, [closed_trade(fills[:2]), closed_trade(fills[2:])], closed_count=2)
        self.assertEqual(result["fib"]["daily"]["2026-12-03"]["net"], Decimal("0.2863630099414038"))
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["completeTrades"], 2)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["exitFills"], 5)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["partialFills"], 5)
        self.assertEqual(result["daytrader"]["daily"]["2026-12-03"]["net"], Decimal("2.84031700942982556"))
        self.assertEqual(result["daytrader"]["coverage"]["openPositionRemainingFraction"], "0")

    def test_first_open_trade_before_journal_creation(self):
        stamp = millis("2026-12-03T12:00:00")
        bot = {"closedCount": 0, "position": {"remaining": .6, "fills": [fill(stamp, .4, ".25")]}}
        radar = {"marketTrend": {"daytrader": bot}}
        result = build_report({"demo": []}, radar, REVISION)["daytrader"]
        row = result["daily"]["2026-12-03"]
        self.assertEqual((row["completeTrades"], row["partialFills"], row["net"]), (0, 1, Decimal(".25")))
        self.assertFalse(result["coverage"]["journalTruncated"])

    def test_initial_producer_state_with_confirmed_zero(self):
        bot = {"closedCount": 0, "realizedBeforeFundingUSDT": 0}
        radar = {"marketTrend": {"daytrader": bot}}
        result = build_report({"demo": []}, radar, REVISION)
        self.assertIn("keine gespeicherten Ausstiege | 0 | 0 | 0,000000", render(result))

    def test_only_untimed_exits_do_not_claim_zero_partial_fills(self):
        result = snapshot(trades=[closed_trade([fill(None, .4, ".25")])], closed_count=1)
        self.assertIn("keine datierten Ausstiege | nicht verfügbar | nicht verfügbar", render(result))
        self.assertIn("1 ohne Zeit", render(result))

    def test_revision_must_be_a_full_commit_sha(self):
        with self.assertRaisesRegex(ValueError, "full lowercase 40-character"):
            build_report({"demo": []}, {"marketTrend": {"daytrader": {"trades": []}}}, "main")


if __name__ == "__main__":
    unittest.main()

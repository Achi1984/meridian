#!/usr/bin/env python3
"""Summarize Fib demo and observed volume-Daytrader exits from one pinned snapshot."""

import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo


VIENNA = ZoneInfo("Europe/Vienna")


def number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() else None


def timestamp(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not Decimal(str(value)).is_finite() or value < 0:
        return None
    try:
        return datetime.fromtimestamp(value / 1000, timezone.utc).astimezone(VIENNA)
    except (OverflowError, OSError, ValueError):
        return None


def day_key(value):
    moment = timestamp(value)
    return moment.date().isoformat() if moment else None


def valid_amount(value):
    parsed = number(value)
    return parsed


def new_day():
    return {"completeTrades": 0, "exitFills": 0, "net": Decimal(0),
            "partialFills": 0, "unknownPartialFills": 0,
            "unknownNet": 0, "observedRecords": 0}


def add_record(days, key, *, trade=False, fill=False, partial=None, net=None):
    if key is None:
        return False
    row = days.setdefault(key, new_day())
    row["observedRecords"] += 1
    row["completeTrades"] += int(trade)
    row["exitFills"] += int(fill)
    if fill:
        if partial is None:
            row["unknownPartialFills"] += 1
        else:
            row["partialFills"] += int(partial)
    if net is None:
        row["unknownNet"] += 1
    else:
        row["net"] += net
    return True


def report_fib(fib):
    rows = fib.get("demo")
    if not isinstance(rows, list):
        raise ValueError("fib-demo.json must contain a demo array")
    days = {}
    closed = untimed = unknown_net = 0
    stamps = []
    for trade in rows:
        if not isinstance(trade, dict) or trade.get("frame") != "15m" or trade.get("state") != "closed":
            continue
        closed += 1
        exit_at = trade.get("okxExitFill", {}).get("fillTime") if isinstance(
            trade.get("okxExitFill"), dict) else None
        exit_at = exit_at or trade.get("exitFillAt")
        key = day_key(exit_at)
        if key is None:
            untimed += 1
        else:
            stamps.append(exit_at)
        funding = valid_amount(trade.get("fundingUSDC"))
        declared_net = valid_amount(trade.get("demoNetUSDC"))
        after_fees = valid_amount(trade.get("afterFees"))
        net = declared_net if declared_net is not None and funding is not None else (
            after_fees + funding if after_fees is not None and funding is not None else None)
        unknown_net += int(net is None)
        add_record(days, key, trade=True, net=net)

    return {
        "currency": "USDC",
        "netBasis": "after fees and funding",
        "daily": days,
        "coverage": {
            "asOf": fib.get("asOf"),
            "closed15mTradesInJournal": closed,
            "closedTradesWithoutExitTime": untimed,
            "tradesWithoutKnownNet": unknown_net,
            "firstObservedExit": min(stamps) if stamps else None,
            "lastObservedExit": max(stamps) if stamps else None,
            "partialFillLedgerAvailable": False,
            "journalTruncated": None,
            "daysWithoutRowsAreZero": False,
        },
    }


def position_valuation(position):
    if not isinstance(position, dict):
        return None
    remaining = number(position.get("remaining"))
    mark = number(position.get("markPrice"))
    marked_at = timestamp(position.get("markAt"))
    opened_at = timestamp(position.get("observedAt"))
    if remaining is None or not 0 < remaining <= 1 or mark is None or mark <= 0:
        return None
    if not marked_at or not opened_at or marked_at < opened_at:
        return None
    fills = position.get("fills", [])
    if not isinstance(fills, list):
        return None
    for fill in fills:
        filled_at = timestamp(fill.get("at")) if isinstance(fill, dict) else None
        if not filled_at or filled_at > marked_at:
            return None
    pnl = number(position.get("openPnlBeforeFundingUSDT"))
    if pnl is None or position.get("side") not in ("long", "short"):
        return None
    return {"side": position["side"], "remaining": remaining, "mark": mark,
            "at": position["markAt"], "pnl": pnl}


def report_daytrader(radar):
    market = radar.get("marketTrend")
    bot = market.get("daytrader") if isinstance(market, dict) else None
    if not isinstance(bot, dict):
        raise ValueError("short-radar.json must contain marketTrend.daytrader")
    # The producer creates the journal only when the first position closes.
    trades = bot.get("trades", [])
    if not isinstance(trades, list):
        raise ValueError("marketTrend.daytrader.trades must be an array")

    days = {}
    untimed_fills = unknown_net = incomplete_trades = 0
    retained_fills = 0

    def consume_position(position, is_closed):
        nonlocal untimed_fills, unknown_net, incomplete_trades, retained_fills
        if not isinstance(position, dict):
            incomplete_trades += int(is_closed)
            return
        fills = position.get("fills")
        if not isinstance(fills, list):
            incomplete_trades += int(is_closed)
            return
        last_key = None
        all_fills_timed = True
        for fill in fills:
            if not isinstance(fill, dict):
                untimed_fills += 1
                all_fills_timed = False
                continue
            retained_fills += 1
            key = day_key(fill.get("at"))
            pnl = valid_amount(fill.get("pnlBeforeFundingUSDT"))
            fraction = number(fill.get("fraction"))
            partial = fraction is not None and 0 < fraction < 1
            if key is None:
                untimed_fills += 1
                all_fills_timed = False
            else:
                add_record(days, key, fill=True,
                           partial=partial if fraction is not None and 0 < fraction <= 1 else None,
                           net=pnl)
                last_key = key
            unknown_net += int(pnl is None)
        if is_closed:
            remaining = number(position.get("remaining"))
            if remaining == 0 and last_key is not None and all_fills_timed:
                days[last_key]["completeTrades"] += 1
            else:
                incomplete_trades += 1

    for trade in trades:
        consume_position(trade, True)

    position = bot.get("position")
    if position is not None:
        consume_position(position, False)

    lifetime_closed = bot.get("closedCount")
    if isinstance(lifetime_closed, bool) or not isinstance(lifetime_closed, int) or lifetime_closed < 0:
        lifetime_closed = None
    truncation = (lifetime_closed > len(trades) if lifetime_closed is not None and
                  lifetime_closed >= len(trades) else False if lifetime_closed == len(trades) else None)
    remaining = (number(position.get("remaining")) if isinstance(position, dict) else
                 Decimal(0) if "position" not in bot else None)
    retained_times = [
        trade.get("signalClose") for trade in trades if isinstance(trade, dict) and
        timestamp(trade.get("signalClose")) is not None
    ]
    if isinstance(position, dict) and timestamp(position.get("signalClose")) is not None:
        retained_times.append(position["signalClose"])

    return {
        "currency": "USDT",
        "netBasis": "realized before funding",
        "positionValuation": position_valuation(position),
        "daily": days,
        "coverage": {
            "asOf": radar.get("asOf"),
            "lastMarketTrendClose": market.get("closedAt"),
            "lifetimeClosedTrades": lifetime_closed,
            "retainedClosedTrades": len(trades),
            "retainedExitFills": retained_fills,
            "confirmedNoExits": (lifetime_closed == 0 and not trades and not retained_fills
                                 and not untimed_fills and (remaining == 0 or remaining == 1)
                                 and number(bot.get("realizedBeforeFundingUSDT")) == 0),
            "journalTruncated": truncation,
            "closedTradesNotFullyRecorded": incomplete_trades,
            "fillsWithoutTime": untimed_fills,
            "fillsWithoutKnownPnl": unknown_net,
            "retainedHistoryFrom": min(retained_times) if retained_times else None,
            "retainedHistoryTo": max(retained_times) if retained_times else None,
            "openPositionRemainingFraction": str(remaining) if remaining is not None else None,
            "daysWithoutRowsAreZero": False,
        },
    }


def build_report(fib, radar, revision, compound=None):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("revision must be a full lowercase 40-character Git SHA")
    if not isinstance(fib, dict) or not isinstance(radar, dict):
        raise ValueError("snapshot inputs must be JSON objects")
    report = {
        "revision": revision,
        "timezone": "Europe/Vienna",
        "fib": report_fib(fib),
        "daytrader": report_daytrader(radar),
    }
    if compound is not None:
        if not isinstance(compound, dict):
            raise ValueError("btc-compound-paper.json must be a JSON object")
        report["compoundClock"] = {"asOf": compound.get("asOf"), "cursor": compound.get("cursor")}
    return report


def display_number(value):
    if value is None:
        return "nicht verfügbar"
    return f"{value:.6f}".replace(".", ",")


def display_count(value):
    return "nicht verfügbar" if value is None else str(value)


def display_timestamp(value):
    moment = timestamp(value)
    return moment.strftime("%d.%m.%Y %H:%M %Z") if moment else "nicht verfügbar"


def display_status(value):
    return "ja" if value is True else "nein" if value is False else "nicht verfügbar"


def source_clock(as_of, checked_at):
    recorded = timestamp(as_of)
    if recorded is None:
        return "Datenstand und Alter unbekannt"
    label = recorded.strftime("%d.%m.%Y %H:%M:%S %Z")
    if checked_at is None:
        return label
    age = int((checked_at.timestamp() - recorded.timestamp()))
    if checked_at.timestamp() < recorded.timestamp():
        return f"{label} (nach dem Prüfzeitpunkt)"
    minutes, seconds = divmod(age, 60)
    return f"{label} (Alter {minutes} min {seconds} s)"


def render(report, checked_at=None):
    lines = [
        "# Fib-15m- und Volumen-Daytrader-Auswertung",
        "",
        f"- Datenstand: `{report['revision']}`",
        f"- OKX Fib Demo: {source_clock(report['fib']['coverage']['asOf'], checked_at)}",
        f"- Daytrader Paper: {source_clock(report['daytrader']['coverage']['asOf'], checked_at)}",
    ]
    if "compoundClock" in report:
        clock = report["compoundClock"]
        lines.append(f"- BTC Short Compounder Paper: {source_clock(clock['asOf'], checked_at)}"
                     f" · zuletzt verarbeitete Kerze {display_timestamp(clock['cursor'])}")
    lines += [
        f"- Handelstag: Europe/Vienna; Fib netto in USDC inklusive Funding, "
        "Daytrader realisiert in USDT vor Funding.",
        "- Es werden nur tatsächlich gespeicherte Schluss-/Exit-Ereignisse ausgewiesen. "
        "Tage ohne Journaleintrag sind nicht als Nullergebnis belegt.",
        "",
        "## OKX Fib Demo · 15m",
        "",
        "| Wiener Tag | Vollständige Trades | Teilfüllungen | Realisiert netto (USDC) | Beobachtete Einträge |",
        "|---|---:|---:|---:|---:|",
    ]
    fib = report["fib"]
    for day, row in sorted(fib["daily"].items()):
        net = None if row["unknownNet"] else row["net"]
        lines.append(
            f"| {day} | {row['completeTrades']} | nicht erfasst | "
            f"{display_number(net)} | {row['observedRecords']} |")
    if not fib["daily"]:
        lines.append("| keine datierten Abschlüsse | nicht verfügbar | nicht erfasst | "
                     "nicht verfügbar | 0 |")
    coverage = fib["coverage"]
    lines += [
        "",
        f"- Abdeckung im Snapshot: {coverage['closed15mTradesInJournal']} geschlossene 15m-Demo-Trades; "
        f"beobachtete Exit-Zeitspanne {display_timestamp(coverage['firstObservedExit'])} bis "
        f"{display_timestamp(coverage['lastObservedExit'])}; "
        f"{coverage['closedTradesWithoutExitTime']} ohne Exit-Zeit; "
        f"{coverage['tradesWithoutKnownNet']} ohne belegtes Netto; "
        f"Teilfüllungen werden im Fib-Journal nicht einzeln gespeichert. "
        f"Journal-Kürzung: {display_status(coverage['journalTruncated'])}.",
        "",
        "## Volumen-Daytrader Paper",
        "",
        "| Wiener Tag | Vollständige Trades | Teilfüllungen | Realisiert vor Funding (USDT) | Beobachtete Einträge |",
        "|---|---:|---:|---:|---:|",
    ]
    daytrader = report["daytrader"]
    for day, row in sorted(daytrader["daily"].items()):
        net = None if row["unknownNet"] else row["net"]
        lines.append(
            f"| {day} | {row['completeTrades']} | "
            f"{'nicht verfügbar' if row['unknownPartialFills'] else row['partialFills']} | "
            f"{display_number(net)} | {row['observedRecords']} |")
    if not daytrader["daily"]:
        coverage = daytrader["coverage"]
        if coverage["confirmedNoExits"]:
            lines.append("| keine gespeicherten Ausstiege | 0 | 0 | 0,000000 | 0 |")
        else:
            lines.append("| keine datierten Ausstiege | nicht verfügbar | nicht verfügbar | nicht verfügbar | 0 |")
    coverage = daytrader["coverage"]
    lines += [
        "",
        f"- Abdeckung im Snapshot: {coverage['retainedClosedTrades']} gespeicherte "
        f"Trades von {display_count(coverage['lifetimeClosedTrades'])} kumulativ geschlossenen; "
        f"gespeicherte Trade-Signale {display_timestamp(coverage['retainedHistoryFrom'])} bis "
        f"{display_timestamp(coverage['retainedHistoryTo'])}; "
        f"Journal-Kürzung: {display_status(coverage['journalTruncated'])}; "
        f"{coverage['closedTradesNotFullyRecorded']} unvollständige Trades; "
        f"{coverage['retainedExitFills']} gespeicherte Ausstiege, "
        f"{coverage['fillsWithoutTime']} ohne Zeit, "
        f"{coverage['fillsWithoutKnownPnl']} ohne belegtes Netto; "
        f"offene Restmenge: {coverage['openPositionRemainingFraction'] or 'nicht verfügbar'}.",
        "- Summen enthalten ausschließlich realisierte Fills; Funding und offene Mark-to-Market-PnL "
        "sind nicht enthalten.",
        "",
    ]
    valuation = daytrader["positionValuation"]
    if valuation:
        lines.append(f"Letzte Bewertung am {display_timestamp(valuation['at'])}: "
                     f"{valuation['side'].upper()}, Rest {valuation['remaining']:.2%}, "
                     f"Bewertungskurs {display_number(valuation['mark'])} USDT, "
                     f"offene PnL vor Funding {display_number(valuation['pnl'])} USDT.")
    elif number(coverage["openPositionRemainingFraction"]) != 0:
        lines.append("Bewertung der Restposition: nicht verfügbar.")
    return "\n".join(lines)


def json_file(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise argparse.ArgumentTypeError(f"cannot read {path}: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Full Git commit SHA of the shared snapshot")
    parser.add_argument("--fib-demo", required=True, help="fib-demo.json from that snapshot")
    parser.add_argument("--short-radar", required=True, help="short-radar.json from that snapshot")
    parser.add_argument("--btc-compound", help="Optional btc-compound-paper.json from the same snapshot")
    parser.add_argument("--output", help="Markdown output file (default: stdout)")
    parser.add_argument("--checked-at", help="ISO 8601 report time with UTC offset for reproducible ages")
    args = parser.parse_args()
    try:
        checked_at = (datetime.fromisoformat(args.checked_at.replace("Z", "+00:00"))
                      if args.checked_at else datetime.now(timezone.utc))
        if checked_at.utcoffset() is None:
            raise ValueError("--checked-at requires a UTC offset")
        compound = json_file(args.btc_compound) if args.btc_compound else None
        if args.btc_compound and compound is None:
            raise ValueError("btc-compound-paper.json must be a JSON object")
        report = build_report(json_file(args.fib_demo), json_file(args.short_radar), args.revision, compound)
    except (ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))
    rendered = render(report, checked_at)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()

"""Separate prospective BTC hybrid comparison. Public market data only; no orders."""
import argparse
import copy
import hashlib
import json
import time
from pathlib import Path
from unittest.mock import patch

import btc_compound_paper as model
import btc_regime_hybrid as hybrid

HOUR = model.HOUR
DAY = 24 * HOUR
VERSION = "btc-hybrid-short-exception-v1"
ARMS = ("control", "exception")


def announce(now):
    start = ((now + 48 * HOUR + HOUR - 1) // HOUR) * HOUR
    return {
        "version": VERSION, "instrument": model.SYMBOL, "announcedAt": now,
        "start": start, "end": start + 28 * DAY, "through": start,
        "phase": "scheduled", "asOf": now, "publication": None,
        "rules": "Existing BTC regime hybrid; exception only for bearish shorts with "
                 "4h trend failing and a green pullback followed by a close below its low. "
                 "Same original stop, trailing stop, sizing, 5bp fee and 3bp slippage.",
        "basis": "Hourly candle replay, not orders. Funding uses realized public receipts "
                 "and hour-open notional; settlement mark prices are not observed. Unknown "
                 "coverage is modeled as zero and explicitly flagged, not proof of zero; "
                 "net, sizing and drawdown may be estimates. Catchups are retrospective "
                 "modeled fills, not contemporaneous observations. No automatic adoption. "
                 "Missing-data hours are unevaluated; missing signal count is unknown. "
                 "Unverified funding is not retroactively corrected.",
        "books": {arm: hybrid.ledger() for arm in ARMS},
        "signals": {"additionalCandidates": [], "additionalOpened": [], "occupied": [],
                    "displacedStandardEntries": [], "invalidOpen": [], "riskExhausted": [],
                    "missingDataHours": 0, "missingSignalCount": None},
        "gaps": [], "catchups": [], "fundingSchedules": [], "scheduleErrors": [],
        "hourly": [], "dataBatches": [],
    }


def validate(report, publication, now):
    start = report["start"]
    if (report["version"] != VERSION or report["instrument"] != model.SYMBOL
            or start % HOUR or report["end"] != start + 28 * DAY
            or not report["announcedAt"] < start
            or not start <= report["through"] <= report["end"]
            or report["through"] % HOUR):
        raise ValueError("invalid study state")
    if not isinstance(publication, dict) or set(publication) != {"commit", "committedAt"}:
        raise ValueError("pre-start publication commit required")
    published_at = publication["committedAt"]
    sha = publication["commit"]
    if (not isinstance(published_at, int) or not isinstance(sha, str) or len(sha) != 40
            or any(c not in "0123456789abcdef" for c in sha)
            or not report["announcedAt"] - 1000 <= published_at < start):
        raise ValueError("pre-start publication commit required")
    if published_at > now:
        raise ValueError("publication is in the future")
    existing = report.get("publication")
    if existing is not None and existing != publication:
        raise ValueError("publication evidence changed")


def exception_stop(bars, t, direction, result):
    if direction != -1 or result != (None, "4h-Trend fehlt"):
        return None
    pull, confirm = bars[t - 2 * HOUR], bars[t - HOUR]
    if pull[3] <= pull[0] or confirm[3] >= pull[2]:
        return None
    return max(pull[1], confirm[1])


def advance(report, bars, rates, t, now):
    direction = hybrid.regime(bars, t)["direction"]
    setup = model.setup(bars, t, direction) if direction else (None, "neutral")
    extra_stop = exception_stop(bars, t, direction, setup)
    signals_report = report["signals"]
    signals_report.setdefault("displacedStandardEntries", [])
    exception_book = report["books"]["exception"]
    prior_position = exception_book["position"]
    prior_exception_position = bool(
        prior_position
        and prior_position["at"] < t
        and any(
            event["hour"] == prior_position["at"] and event.get("direction", -1) == -1
            for event in signals_report["additionalOpened"]
        )
    )
    event = None
    if extra_stop is not None:
        event = {"hour": t, "observedAt": now}
        signals_report["additionalCandidates"].append(event)
        book = exception_book
        if book["position"]:
            signals_report["occupied"].append(event)
        elif bars[t][0] >= extra_stop:
            signals_report["invalidOpen"].append(event)
    control_book = report["books"]["control"]
    trades_before = {arm: len(report["books"][arm]["trades"]) for arm in ARMS}
    for arm in ARMS:
        book = report["books"][arm]
        position = book["position"]
        rate, known = model.funding_for_hour(t, rates, report["fundingSchedules"])
        if position and not known:
            position.setdefault("unverifiedFundingHours", []).append(t)
        old_count = len(book["trades"])
        signals = [direction] if setup[0] is not None else []
        is_extra = arm == "exception" and extra_stop is not None and not position
        if is_extra:
            signals = [-1]
        if is_extra:
            # step() calls its own setup; override only this one invocation.
            with patch.object(model, "setup", return_value=(extra_stop, "exception")):
                hybrid.advance(book, "hybrid", bars, t, direction, rate, signals)
        else:
            hybrid.advance(book, "hybrid", bars, t, direction, rate, signals)
        if position and len(book["trades"]) > old_count:
            book["trades"][-1]["unverifiedFundingHours"] = position.get("unverifiedFundingHours", [])
        if is_extra and bars[t][0] < extra_stop:
            opened = (book["position"] is not None and book["position"]["at"] == t) or (
                len(book["trades"]) > old_count and book["trades"][-1]["entryBar"] == t)
            if opened:
                signals_report["additionalOpened"].append({**event, "direction": -1})
            else:
                signals_report["riskExhausted"].append(event)
    control_entered = (
        control_book["position"] is not None
        and control_book["position"]["at"] == t
        and control_book["sign"] == direction
    ) or any(
        trade.get("entryBar") == t and trade.get("side") == direction
        for trade in control_book["trades"][trades_before["control"]:]
    )
    exception_entered = (
        exception_book["position"] is not None
        and exception_book["position"]["at"] == t
        and exception_book["sign"] == direction
    ) or any(
        trade.get("entryBar") == t and trade.get("side") == direction
        for trade in exception_book["trades"][trades_before["exception"]:]
    )
    if setup[0] is not None and prior_exception_position and control_entered and not exception_entered:
        signals_report["displacedStandardEntries"].append({
            "hour": t, "direction": direction, "reason": "prior_exception_position_occupied",
            "observedAt": now,
        })


def results(report):
    out = {}
    for arm, book in report["books"].items():
        account = book["compound"]
        position = book["position"]
        incomplete = sum(bool(tr.get("unverifiedFundingHours")) for tr in book["trades"])
        out[arm] = {
            "realizedNet": account["balance"] - 1000,
            "openNet": account["equity"] - account["balance"],
            "totalNet": account["equity"] - 1000,
            "maxDrawdown": account["drawdown"], "closed": account["closed"],
            "openSide": book["sign"],
            "closedTradesWithUnverifiedFunding": incomplete,
            "openUnverifiedFundingHours": position.get("unverifiedFundingHours", []) if position else [],
            "fundingVerified": not incomplete and not (position and position.get("unverifiedFundingHours")),
        }
    return out


def observe_schedule(report, clock):
    quote, = model.read("public/funding-rate", instId=model.SYMBOL)
    observed_at = clock()
    observed, due = int(quote["ts"]), int(quote["fundingTime"])
    if quote["instId"] != model.SYMBOL or observed > observed_at or due % HOUR:
        raise ValueError("invalid funding schedule")
    # First observation is this run, not the exchange's possibly older quote time.
    schedule = [observed_at, due]
    if observed_at < due and schedule not in report["fundingSchedules"]:
        report["fundingSchedules"].append(schedule)


def update(previous, now, publication=None, *, clock=None):
    clock = clock or (lambda: now)
    if not previous:
        return announce(now)
    report = copy.deepcopy(previous)
    validate(report, publication, now)
    report["publication"] = publication
    report["asOf"] = now
    first = report["through"]
    end = min(now // HOUR * HOUR, report["end"])
    if end <= first:
        if now < report["start"]:
            try:
                observe_schedule(report, clock)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                report["scheduleErrors"].append({"observedAt": clock(), "error": str(exc)})
        report["asOf"] = clock()
        report["results"] = results(report)
        return report
    # Do not publish partially advanced ledgers if any data or computation fails.
    try:
        bars = model.series(first - 30 * DAY, end)
        rates = model.funding(first, end)
        observe_schedule(report, clock)
        observed_at = clock()
        updated = copy.deepcopy(report)
        for t in range(first, end, HOUR):
            advance(updated, bars, rates, t, observed_at)
            updated["hourly"].append({"hour": t, "through": t + HOUR,
                                      "observedAt": observed_at, "accounts": results(updated)})
        evidence = json.dumps({"bars": sorted(bars.items()), "rates": sorted(rates.items())},
                              separators=(",", ":"), allow_nan=False).encode()
        updated["dataBatches"].append({"from": first, "through": end, "observedAt": observed_at,
                                       "sha256": hashlib.sha256(evidence).hexdigest(),
                                       "fundingReceipts": {str(t): rates[t] for t in sorted(rates)
                                                           if first <= t < end}})
        updated["through"] = end
        updated["asOf"] = clock()
        updated["phase"] = "final" if end == report["end"] else "forward"
        updated["signals"]["missingDataHours"] = 0
        if now - first > 2 * HOUR:
            updated["catchups"].append({"from": first, "through": end, "observedAt": observed_at,
                                        "hours": (end - first) // HOUR})
        updated["results"] = results(updated)
        return updated
    except (ValueError, KeyError, TypeError, OSError) as exc:
        report["asOf"] = clock()
        gap = {"from": first, "through": end, "observedAt": report["asOf"],
               "error": str(exc), "unevaluatedHours": (end - first) // HOUR}
        report["gaps"].append(gap)
        report["phase"] = "blocked"
        # These are unevaluated hours, not asserted missing signals.
        report["signals"]["missingDataHours"] = gap["unevaluatedHours"]
        report["results"] = results(report)
        return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--published-at", type=int)
    parser.add_argument("--published-sha")
    args = parser.parse_args()
    previous = json.loads(args.path.read_text()) if args.path.exists() else None
    publication = ({"commit": args.published_sha, "committedAt": args.published_at}
                   if args.published_sha is not None or args.published_at is not None else None)
    clock = lambda: int(time.time() * 1000)
    report = update(previous, clock(), publication, clock=clock)
    args.path.write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("phase", "start", "end", "through", "asOf")}))


if __name__ == "__main__":
    main()

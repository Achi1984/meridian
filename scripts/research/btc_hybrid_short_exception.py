"""Separate prospective BTC hybrid comparison. Public market data only; no orders."""
import argparse
import copy
from datetime import datetime, timezone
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
PUBLICATION_LEAD = 48 * HOUR
ANNOUNCEMENT_BUFFER = 72 * HOUR


def announce(now):
    start = ((now + ANNOUNCEMENT_BUFFER + HOUR - 1) // HOUR) * HOUR
    report = {
        "version": VERSION, "instrument": model.SYMBOL, "announcedAt": now,
        "start": start, "end": start + 28 * DAY, "through": start,
        "phase": "scheduled", "asOf": now, "publication": None,
        "publicationStatus": "awaiting_remote_observation",
        "announcementHistory": [],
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
    report["announcementVersion"] = announcement_version(report)
    return report


def announcement_version(report):
    announcement = {key: report[key] for key in
                    ("version", "instrument", "announcedAt", "start", "end", "rules", "basis")}
    encoded = json.dumps(announcement, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def validate(report, now):
    start = report["start"]
    if (report["version"] != VERSION or report["instrument"] != model.SYMBOL
            or start % HOUR or report["end"] != start + 28 * DAY
            or not report["announcedAt"] < start
            or not start <= report["through"] <= report["end"]
            or report["through"] % HOUR
            or report.get("announcementVersion") != announcement_version(report)):
        raise ValueError("invalid study state")


def valid_observation(report, observation, now):
    fields = {"announcementVersion", "remoteCommit", "observedAt"}
    if not isinstance(observation, dict) or set(observation) not in (fields, fields | {"observedAtUtc"}):
        return False
    observed_at, commit = observation["observedAt"], observation["remoteCommit"]
    valid = (
        observation["announcementVersion"] == announcement_version(report)
        and type(observed_at) is int
        and report["announcedAt"] <= observed_at <= now
        and isinstance(commit, str) and len(commit) == 40
        and all(char in "0123456789abcdef" for char in commit)
    )
    if valid and "observedAtUtc" in observation:
        valid = observation["observedAtUtc"] == publication_record(
            {key: observation[key] for key in fields}
        )["observedAtUtc"]
    return valid


def publication_record(observation):
    observed_at = observation["observedAt"]
    return {
        **observation,
        "observedAtUtc": datetime.fromtimestamp(observed_at / 1000, timezone.utc)
        .isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


def study_started(report):
    return (
        report["through"] > report["start"]
        or bool(report.get("hourly"))
        or bool(report.get("dataBatches"))
        or report["phase"] in ("forward", "final")
        or any(book.get("position") or book.get("trades") for book in report["books"].values())
    )


def reschedule(report, now, proof):
    old = {
        "announcementVersion": report["announcementVersion"],
        "announcedAt": report["announcedAt"],
        "start": report["start"],
        "publication": proof,
        "supersededAt": now,
    }
    report["announcementHistory"].append(old)
    replacement = announce(now)
    for key in ("announcedAt", "start", "end", "through", "phase", "asOf",
                "announcementVersion", "publication"):
        report[key] = replacement[key]
    report["publicationStatus"] = "awaiting_remote_observation"
    return report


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


def update(previous, now, remote_observation=None, *, clock=None):
    clock = clock or (lambda: now)
    if not previous:
        return announce(now)
    report = copy.deepcopy(previous)
    report.setdefault("announcementHistory", [])
    report.setdefault("announcementVersion", announcement_version(report))
    if not valid_observation(report, report.get("publication"), now):
        report["publication"] = None
    validate(report, now)
    started = study_started(report)
    stored_proof = report.get("publication")
    if remote_observation is not None:
        if not valid_observation(report, remote_observation, now):
            report["publicationStatus"] = "remote_observation_unavailable_or_mismatched"
            report["results"] = results(report)
            return report
        fresh_proof = publication_record(remote_observation)
        if valid_observation(report, stored_proof, now):
            proof = min((stored_proof, fresh_proof), key=lambda item: item["observedAt"])
        else:
            proof = fresh_proof
    elif valid_observation(report, stored_proof, now):
        proof = stored_proof
    else:
        report["publicationStatus"] = "awaiting_remote_observation"
        report["results"] = results(report)
        return report
    report["publication"] = proof
    report["publicationStatus"] = "verified"
    report["asOf"] = now
    if proof["observedAt"] + PUBLICATION_LEAD > report["start"]:
        if started:
            report["publicationStatus"] = "insufficient_lead_started_study_not_rescheduled"
            report["results"] = results(report)
            return report
        return reschedule(report, now, proof)
    if now < report["start"]:
        report["publicationStatus"] = "verified_waiting_for_start"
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
    parser.add_argument("--remote-observed-at", type=int)
    parser.add_argument("--remote-commit")
    args = parser.parse_args()
    previous = json.loads(args.path.read_text()) if args.path.exists() else None
    observation = None
    if args.remote_observed_at is not None and args.remote_commit is not None and previous:
        observation = {
            "announcementVersion": announcement_version(previous),
            "remoteCommit": args.remote_commit,
            "observedAt": args.remote_observed_at,
        }
    clock = lambda: int(time.time() * 1000)
    report = update(previous, clock(), observation, clock=clock)
    args.path.write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("phase", "start", "end", "through", "asOf")}))


if __name__ == "__main__":
    main()

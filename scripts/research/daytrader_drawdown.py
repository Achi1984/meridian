"""Measure observed intraday drawdown from archived short-radar.json snapshots.

Run with a Vienna ISO date followed by snapshot file paths from one continuous
paper campaign. Amounts are cumulative PnL in USDT before funding. Deposits,
starting capital and intrabar extremes are outside the journal.
"""

import argparse
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from fib_daytrader_snapshot import (
    number, position_valuation, report_daytrader, timestamp, display_timestamp,
)
from btc_daytrader_decision_quote_replay import calculate_report as decision_quote_report


BAR_MS = 15 * 60 * 1000
MAX_SNAPSHOTS = 96
EVIDENCE_SHA_RE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
GIT_SHA_RE = re.compile(r"[0-9a-f]{40}\Z")
DERIVED_FIELDS = {"daytraderHistory", "daytraderDashboard", "daytraderProvenance"}


def input_digest(snapshot):
    source = {key: value for key, value in snapshot.items() if key not in DERIVED_FIELDS}
    encoded = json.dumps(source, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def observation(snapshot):
    market = snapshot.get("marketTrend") or {}
    bot = market.get("daytrader") or {}
    realized = number(bot.get("realizedBeforeFundingUSDT"))
    bar = market.get("closedAt")
    collected = snapshot.get("asOf")
    if realized is None or not timestamp(bar) or not timestamp(collected):
        return None
    if bar % BAR_MS or not bar <= collected < bar + BAR_MS:
        return None
    if "position" in bot:
        value = position_valuation(bot["position"])
        if value is None or not bar <= value["at"] < bar + BAR_MS:
            return None
        return value["at"], realized + value["pnl"]
    # On a closing scan the quote can arrive after collection began.
    trades = bot.get("trades", [])
    if not isinstance(trades, list):
        return None
    times = [collected]
    for trade in trades:
        fills = trade.get("fills") if isinstance(trade, dict) else None
        if not isinstance(fills, list) or not fills:
            return None
        for fill in fills:
            if not isinstance(fill, dict) or not timestamp(fill.get("at")):
                return None
            times.append(fill["at"])
    observed = max(times)
    return (observed, realized) if observed < bar + BAR_MS else None


def analyze(paths, day):
    snapshots = []
    for path in paths:
        snapshot = json.loads(path.read_text())
        moment = timestamp(snapshot.get("asOf"))
        if moment is None:
            raise ValueError(f"{path}: missing snapshot time")
        if moment.date() != day:
            continue
        snapshots.append(snapshot)
    points, unknown = analyze_snapshots(snapshots, day)
    if len(points) < 2:
        raise ValueError("at least two distinct valued observations required")
    return points, unknown, *drawdown(points)


def analyze_snapshots(snapshots, day):
    points = {}
    unknown = 0
    for snapshot in snapshots:
        moment = timestamp(snapshot.get("asOf"))
        if moment is None:
            raise ValueError("snapshot has missing time")
        if moment.date() != day:
            continue
        point = observation(snapshot)
        if point is None:
            unknown += 1
            continue
        at, equity = point
        if timestamp(at).date() != day:
            continue
        if at in points and points[at] != equity:
            raise ValueError(f"conflicting values at {at}")
        points[at] = equity
    ordered = sorted(points.items())
    return ordered, unknown


def drawdown(points):
    if not points:
        return Decimal(0), None
    peak_at, peak = points[0]
    worst = Decimal(0)
    interval = None
    for at, equity in points:
        if equity > peak:
            peak_at, peak = at, equity
        if peak - equity > worst:
            worst = peak - equity
            interval = (peak_at, at)
    return worst, interval


def history_point(revision, snapshot):
    observed_at = timestamp(snapshot.get("asOf"))
    if observed_at is None:
        raise ValueError("snapshot has missing time")
    bot = (snapshot.get("marketTrend") or {}).get("daytrader") or {}
    closed = bot.get("closedCount")
    if isinstance(closed, bool) or not isinstance(closed, int) or closed < 0:
        closed = None
    point = observation(snapshot)
    if point is None or timestamp(point[0]).date() != observed_at.date():
        at, equity = None, None
    else:
        at, value = point
        equity = str(value)
    return {
        "revision": revision,
        "asOf": snapshot["asOf"],
        "closedCount": closed,
        "valuationAt": at,
        "equityUSDT": equity,
    }


def versioned_history(prior, prior_revision, current, current_revision):
    current_time = timestamp(current.get("asOf")) if isinstance(current, dict) else None
    if current_time is None:
        raise ValueError("snapshot has missing time")
    history = prior.get("daytraderHistory") if isinstance(prior, dict) else None
    if not isinstance(history, list):
        history = []
        prior_as_of = timestamp(prior.get("asOf")) if isinstance(prior, dict) else None
        if prior_as_of and GIT_SHA_RE.fullmatch(prior_revision or ""):
            history.append(history_point(prior_revision, prior))
    else:
        normalized = []
        valid = True
        for item in history:
            if not isinstance(item, dict):
                valid = False
                break
            source_time = timestamp(item.get("asOf"))
            if source_time is None:
                valid = False
                break
            if source_time.date() != current_time.date():
                continue
            revision = item.get("revision")
            closed = item.get("closedCount")
            at = item.get("valuationAt")
            equity = item.get("equityUSDT")
            if (not isinstance(revision, str) or not EVIDENCE_SHA_RE.fullmatch(revision) or
                    isinstance(closed, bool) or not isinstance(closed, int) or closed < 0 or
                    ((at is None) != (equity is None)) or
                    (at is not None and (timestamp(at) is None or number(equity) is None))):
                valid = False
                break
            normalized.append(item)
        history = normalized if valid else []
    if not EVIDENCE_SHA_RE.fullmatch(current_revision or ""):
        raise ValueError("observation evidence must be a lowercase SHA-1 or SHA-256 digest")
    history.append(history_point(current_revision, current))
    same_day = []
    for item in history:
        if not isinstance(item, dict) or not EVIDENCE_SHA_RE.fullmatch(item.get("revision", "")):
            continue
        moment = timestamp(item.get("asOf"))
        if moment and moment.date() == current_time.date():
            same_day.append(item)
    unique = []
    seen = set()
    for item in same_day:
        key = (item["asOf"], item["closedCount"], item["valuationAt"], item["equityUSDT"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique[-MAX_SNAPSHOTS:]


def dashboard_report(snapshot, history):
    moment = timestamp(snapshot.get("asOf")) if isinstance(snapshot, dict) else None
    if moment is None:
        raise ValueError("snapshot has missing time")
    day = moment.date()
    realized_report = report_daytrader(snapshot)
    coverage = realized_report["coverage"]
    daily = realized_report["daily"].get(day.isoformat())
    realized = None
    if (daily is not None and daily["unknownNet"] == 0 and
            coverage["journalTruncated"] is False and
            coverage["closedTradesNotFullyRecorded"] == 0 and
            coverage["fillsWithoutTime"] == 0):
        realized = daily["net"]
    elif coverage["confirmedNoExits"]:
        realized = Decimal(0)

    position = snapshot.get("marketTrend", {}).get("daytrader", {}).get("position")
    valuation = position_valuation(position)
    latest = None
    if valuation:
        latest = {
            "at": valuation["at"],
            "pnlBeforeFundingUSDT": str(valuation["pnl"]),
        }

    retained = []
    previous_closed = None
    campaign_revision = None
    unknown = 0
    for item in history[-MAX_SNAPSHOTS:]:
        if not isinstance(item, dict):
            continue
        revision = item.get("revision")
        if not isinstance(revision, str) or not EVIDENCE_SHA_RE.fullmatch(revision):
            continue
        source_time = timestamp(item.get("asOf"))
        if source_time is None or source_time.date() != day:
            continue
        closed = item.get("closedCount")
        if isinstance(closed, bool) or not isinstance(closed, int) or closed < 0:
            retained = []
            previous_closed = None
            campaign_revision = None
            unknown += 1
            continue
        if previous_closed is not None and closed < previous_closed:
            retained = []
            campaign_revision = None
            unknown = 0
        at = item.get("valuationAt")
        equity = number(item.get("equityUSDT"))
        if not timestamp(at) or equity is None or timestamp(at).date() != day:
            unknown += 1
        else:
            retained.append((at, equity, revision))
        if campaign_revision is None:
            campaign_revision = revision
        previous_closed = closed

    by_valuation = {}
    source_revisions = []
    for at, equity, revision in retained:
        observations = by_valuation.setdefault(at, [])
        observations.append((equity, revision))
        source_revisions.append(revision)
    points = []
    conflicting = False
    for at, observations in sorted(by_valuation.items()):
        values = {equity for equity, _ in observations}
        if len(values) != 1:
            conflicting = True
            unknown += len(observations)
            continue
        points.append((at, observations[0][0]))
    distinct_count = len(points)
    gap = max((b[0] - a[0] for a, b in zip(points, points[1:])), default=None)
    loss, interval = drawdown(points) if points else (Decimal(0), None)
    drawdown_available = distinct_count >= 2

    return {
        "day": day.isoformat(),
        "realizedBeforeFundingUSDT": str(realized) if realized is not None else None,
        "openValuation": latest,
        "observedDrawdown": {
            "status": "available" if drawdown_available else "unavailable",
            "reason": ("conflicting valuations" if conflicting and not drawdown_available else
                       "insufficient history" if not drawdown_available else None),
            "usdt": str(loss) if drawdown_available else None,
            "valuationCount": distinct_count,
            "unvaluedSnapshots": unknown,
            "largestGapMs": gap,
            "firstValuationAt": points[0][0] if points else None,
            "lastValuationAt": points[-1][0] if points else None,
            "peakAt": interval[0] if interval else None,
            "troughAt": interval[1] if interval else None,
            "from": interval[0] if interval else None,
            "to": interval[1] if interval else None,
            "campaignRevision": campaign_revision,
            "sourceRevisions": source_revisions,
            "snapshotLimit": MAX_SNAPSHOTS,
        },
    }


def tp1_forward_comparison(snapshot):
    try:
        report = decision_quote_report(snapshot)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError) as exc:
        # Legacy or malformed optional evidence must not prevent the radar update.
        return {"status": "unavailable", "reason": type(exc).__name__}
    paired = report["pairedExitSummary"]["paired"]
    counts = report["counts"]
    excluded_trades = 0
    exclusions = {}
    for sides in report["byTradingDay"].values():
        for summary in sides.values():
            excluded_trades += summary["excluded"]
            for reason, count in summary["exclusions"].items():
                exclusions[reason] = exclusions.get(reason, 0) + count
    return {
        "status": report["forwardStatus"]["state"],
        "message": report["forwardStatus"]["message"],
        "pairsBySide": {
            side: report["bySide"][side]["paired"] for side in ("long", "short")
        },
        "openUnresolved": {
            "openPositions": counts["openPositionNotCompared"],
            "excludedTrades": excluded_trades,
        },
        "tp1ChangedExitPairs": report["pairedExitSummary"]["genuinelyDifferentExitPairs"],
        "paired": paired,
        "differenceUSDT": (
            report["pairedRealizedUSDTBeforeFunding"]["difference"] if paired else None
        ),
        "differenceLabel": "full-at-TP1 variant minus reference",
        "pnlBasis": "realized before funding",
        "exclusions": exclusions,
        "sampleSpan": {
            "from": report["quoteObservationsFrom"],
            "to": report["quoteObservationsTo"],
        },
    }


def publish_dashboard(prior, prior_revision, snapshot, snapshot_revision=None):
    digest = input_digest(snapshot)
    history = versioned_history(prior, prior_revision, snapshot, snapshot_revision or digest)
    enriched = dict(snapshot)
    enriched["daytraderHistory"] = history
    enriched["daytraderDashboard"] = dashboard_report(snapshot, history)
    enriched["daytraderDashboard"]["tp1ForwardComparison"] = tp1_forward_comparison(snapshot)
    enriched["daytraderProvenance"] = {
        "priorRevision": prior_revision if GIT_SHA_RE.fullmatch(prior_revision or "") else None,
        "inputDigest": digest,
        "digestAlgorithm": "sha256",
        "derivedFieldsExcluded": sorted(DERIVED_FIELDS),
    }
    return enriched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat, nargs="?")
    parser.add_argument("snapshots", type=Path, nargs="*")
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--prior-revision")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.snapshot:
        if not args.output:
            parser.error("--output is required with --snapshot")
        prior = json.loads(args.prior.read_text()) if args.prior and args.prior.exists() else {}
        snapshot = json.loads(args.snapshot.read_text())
        enriched = publish_dashboard(prior, args.prior_revision, snapshot)
        args.output.write_text(json.dumps(enriched, allow_nan=False))
        return
    if args.day is None or not args.snapshots:
        parser.error("day and snapshot paths are required")
    points, unknown, loss, interval = analyze(args.snapshots, args.day)
    print(f"{len(points)} distinct valuations; {unknown} unvalued snapshots")
    print(f"Coverage: {display_timestamp(points[0][0])} to {display_timestamp(points[-1][0])}")
    gap = max(b[0] - a[0] for a, b in zip(points, points[1:]))
    print(f"Largest observation gap: {gap / 60000:.1f} minutes")
    print(f"Observed peak-to-trough drawdown before funding: {loss:.6f} USDT")
    if interval:
        print("Peak and trough:", *(display_timestamp(at) for at in interval))


if __name__ == "__main__":
    main()

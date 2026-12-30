"""Forward 24h control: fixed start ranks, same-market 5m closes and logged breakout signals."""
from collections import Counter
from datetime import datetime
import math

STEP = 300_000
DAY = 288 * STEP


def millis(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def freeze(report, now, revision):
    # The next boundary is still in the future when this cohort is registered.
    start = (now // STEP + 1) * STEP
    ranks = Counter(a["rank"] for a in report["assets"] if type(a.get("rank")) is int)
    ids = Counter(a["id"] for a in report["assets"])
    members = {}
    for a in report["assets"]:
        rank = a.get("rank")
        if (type(rank) is not int or not 1 <= rank <= 100 or ranks[rank] != 1
                or ids[a["id"]] != 1 or a.get("fresh") is not True):
            continue
        at = millis(a["rankObservedAt"])
        if not 0 <= now-at <= 2*STEP:
            continue
        market = (a.get("intervals") or {}).get("market") or {}
        tracked = (market.get("exchange") in ("okx", "binance", "kucoin") and market.get("quote") == "USDT"
                   and (market.get("exchange") != "kucoin" or market.get("identitySource") == "coingecko-kucoin-ticker")
                   and isinstance(market.get("base"), str)
                   and market.get("symbol") == (market["base"]+"-USDT" if market["exchange"] in ("okx", "kucoin")
                                                 else market["base"]+"USDT"))
        members[a["id"]] = dict(rank=rank, rankAt=at, exchange=market["exchange"] if tracked else None,
                                 symbol=market["symbol"] if tracked else None, closes={}, firstSignalAt=None)
    return dict(startAt=start, endAt=start+DAY, rankSnapshotAt=millis(report["observedAt"]),
                registeredAt=now, rankRevision=revision, assets=members)


def update_window(window, source, events, now):
    start, end = window["startAt"], window["endAt"]
    through = min(now, end)
    members = window["assets"]
    for e in events:
        member = members.get(e.get("id"))
        if member is None or e.get("type") != "breakout" or not 1 <= e["rank"] <= 100:
            continue
        at = millis(e["detectedAt"])
        if start <= at < end and at <= now and (member["firstSignalAt"] is None or at < member["firstSignalAt"]):
            member["firstSignalAt"] = at
    series = source["observations"]["series"]
    for asset, member in members.items():
        data = series.get(asset) or {}
        if (not member["symbol"] or data.get("exchange") != member["exchange"] or
                data.get("symbol") != member["symbol"] or data.get("quote") != "USDT"):
            continue
        for t, op, close, *_ in data.get("bars", []):
            if t % STEP or not start <= t or t+STEP > through:
                continue
            if t == start and positive(op):
                member.setdefault("startPrice", op)
            if positive(close):
                member["closes"].setdefault(str((t-start)//STEP), close)


def summarize(window, now):
    start, end = window["startAt"], window["endAt"]
    expected = max(0, (min(now, end)-start)//STEP)
    counts = Counter()
    runner_rows = []
    missing = []
    for asset, member in window["assets"].items():
        prices = member["closes"]
        base = member.get("startPrice")
        reached = [int(i) for i, p in prices.items() if base and p/base >= 1.20]
        if len(prices) < expected or (expected and not base):
            missing.append(asset)
        counts["observedCloses"] += len(prices)
        if reached:
            crossed = start+(min(reached)+1)*STEP
            signal = member["firstSignalAt"]
            idx = (signal-start)//STEP-1 if signal is not None else None
            mark = base if idx == -1 else prices.get(str(idx))
            status = ("no_recorded_signal" if signal is None else
                      "signal_by_threshold" if signal <= crossed else "signal_after_threshold")
            counts[status] += 1
            runner_rows.append(dict(asset=asset, rank=member["rank"], exchange=member["exchange"],
                symbol=member["symbol"], startPrice=base, firstObservedThresholdAt=crossed,
                firstSignalAt=signal, firstSignalDelayMs=signal-start if signal is not None else None,
                moveAtSignalPct=round((mark/base-1)*100, 4) if mark else None,
                maxObservedGainPct=round((max(prices.values())/base-1)*100, 4),
                observedCloses=len(prices), detectionStatus=status))
        elif now >= end and base and len(prices) == 288:
            counts["belowThreshold"] += 1
        else:
            counts["unresolved"] += 1
    count = len(window["assets"])
    return dict(startAt=start, endAt=end, rankSnapshotAt=window["rankSnapshotAt"],
                rankRevision=window["rankRevision"], registeredAt=window["registeredAt"],
                status="complete_window" if now >= end else "collecting", retainedRanks=count,
                unknownRanks=100-count, mappedMarkets=sum(bool(a["symbol"]) for a in window["assets"].values()),
                expectedClosesPerAsset=expected,
                observedCloses=counts["observedCloses"], missingCloses=expected*count-counts["observedCloses"],
                assetsWithUnknownPrices=missing, belowThreshold=counts["belowThreshold"],
                unresolved=count-counts["belowThreshold"]-len(runner_rows), observedRunners=len(runner_rows),
                runners=sorted(runner_rows, key=lambda x:x["rank"]))


def update_coverage(state, source, events, now, revision, discovery_report):
    """Call after main paper decisions, against files pinned to one data commit."""
    study = state.setdefault("runnerCoverage", {"recentCompleted": []})
    window = study.get("active")
    if window:
        update_window(window, source, events, now)
        if now >= window["endAt"]:
            study["recentCompleted"] = (study["recentCompleted"]+[summarize(window, now)])[-7:]
            del study["active"]
            window = None
    if not window and 0 <= now-millis(discovery_report["observedAt"]) <= 2*STEP:
        candidate = freeze(discovery_report, now, revision)
        if candidate["assets"]:
            window = study["active"] = candidate
    return dict(method="frozen starting ranks; +20% from first 5m open to any observed same-market 5m close; "
                       "move at first logged Top-100 breakout uses the preceding close or first interval open",
                active=summarize(window, now) if window else None,
                recentCompleted=study["recentCompleted"])

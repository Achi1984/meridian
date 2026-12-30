"""Prospective, sampled-quote paper comparison; never submits orders."""
import copy
import math
import time
from datetime import datetime, timezone

BAR = 900_000
PROTOCOL = {
    "version": 1,
    "start": 1796342400000,  # 2026-12-04 00:00 UTC
    "end": 1796947200000,  # 2026-12-11 00:00 UTC, exclusive
    "entryWindowMs": 300_000,
    "entryQuoteAttempts": 2,
    "entryRetryDelayMs": 250,
    "retestWindowMs": 14_400_000,
    "holdMs": BAR,
    "exitGraceMs": 300_000,
    "stopPct": 0.01,
    "notionalUSDT": 100,
    "capitalUSDT": 300,
    "maxConcurrent": 3,
    "capitalRule": "initial plus realized net less open entry fees and reserved notional",
    "quoteRule": "fresh after each decision; exits-only wakes within existing job",
    "entrySpreadRule": "stop triggered at entry; flatten using a fresh post-entry ask",
    "feePerSide": 0.0008,
    "impactPerSide": 0.0002,
}


def register(previous, now):
    if previous is None:
        if now >= PROTOCOL["start"]:
            return {"status": "unregistered", "reason": "not registered before start"}
        return {"status": "registered", "registeredAt": now,
                "protocol": copy.deepcopy(PROTOCOL), "events": [], "coverage": []}
    state = copy.deepcopy(previous)
    if state.get("status") == "unregistered":
        return state
    if (state.get("status") != "registered" or state.get("protocol") != PROTOCOL
            or not isinstance(state.get("registeredAt"), int)
            or state["registeredAt"] >= PROTOCOL["start"]
            or not isinstance(state.get("events"), list)
            or not isinstance(state.get("coverage"), list)):
        raise ValueError("short radar comparison registration or protocol changed")
    return state


def next_exit_wake(state, now_seconds, target_seconds):
    """Return a wake second within the existing job, or None before its next boundary."""
    hold = state.get("protocol", {}).get("holdMs", BAR)
    dues = [arm["entryAt"] + (0 if arm.get("stopPending") else hold)
            for event in state.get("events", [])
            for arm in (event["immediate"], event["retest"]) if arm["status"] == "open"]
    if not dues or now_seconds >= target_seconds:
        return None
    wake = (min(dues) + 1999)//1000
    if wake <= now_seconds:
        wake = now_seconds + 15
    return wake if wake < target_seconds else None


def _valid_quote(quote, minimum, now):
    try:
        return (minimum <= quote["at"] <= quote["observedAt"] <= now
                and now - quote["at"] <= 10_000
                and all(math.isfinite(quote[k]) and quote[k] > 0 for k in ("bid", "ask"))
                and quote["bid"] <= quote["ask"])
    except (KeyError, TypeError):
        return False


def _finish(arm, quote, reason):
    entry = arm["entryPrice"]
    exit_price = quote["ask"] * (1 + PROTOCOL["impactPerSide"])
    quantity = PROTOCOL["notionalUSDT"] / entry
    gross = quantity * (entry - exit_price)
    fees = quantity * (entry + exit_price) * PROTOCOL["feePerSide"]
    impact = quantity * (arm["entryBid"]-entry + exit_price-quote["ask"])
    arm.update(status="closed", exitAt=quote["observedAt"], exitPrice=exit_price,
               exitReason=reason, grossUSDT=gross, feesUSDT=fees,
               impactUSDT=impact, stopCoverage="sampled only; between quotes unknown",
               netBeforeFundingUSDT=gross-fees)


def _enter(state, event, name, quote):
    arm = event[name]
    stamp = quote["observedAt"]
    occupied = sum(1 for other in state["events"]
                   if other[name].get("account") == "entered"
                   and other[name].get("status") in ("open", "unknown"))
    realized = sum(other[name].get("netBeforeFundingUSDT", 0) for other in state["events"]
                   if other[name].get("account") == "entered"
                   and other[name].get("status") == "closed")
    open_fees = occupied * PROTOCOL["notionalUSDT"] * PROTOCOL["feePerSide"]
    new_fee = PROTOCOL["notionalUSDT"] * PROTOCOL["feePerSide"]
    feasible = (occupied < PROTOCOL["maxConcurrent"] and
                (occupied + 1) * PROTOCOL["notionalUSDT"] + open_fees + new_fee <=
                PROTOCOL["capitalUSDT"] + realized + 1e-9)
    arm.update(status="open", entryAt=stamp,
               entryBid=quote["bid"],
               entryPrice=quote["bid"] * (1-PROTOCOL["impactPerSide"]),
               account="entered" if feasible else "capacity")


def _summary(events, name, account=False):
    arms = [(e, e[name]) for e in events
            if not account or e[name].get("account") == "entered"]
    closed = [(e, a) for e, a in arms if a.get("status") == "closed"]
    closed.sort(key=lambda pair: (pair[1]["exitAt"], pair[0]["id"]))
    daily, symbols, event_days, event_symbols = {}, {}, {}, {}
    statuses = dict(waiting=0, open=0, closed=0, skipped=0, unknown=0)
    reasons = {}
    for event, arm in arms:
        status = arm["status"]
        statuses[status] = statuses.get(status, 0) + 1
        if arm.get("reason"):
            reasons[arm["reason"]] = reasons.get(arm["reason"], 0) + 1
        day = datetime.fromtimestamp(event["detectedAt"]/1000, timezone.utc).date().isoformat()
        event_days[day] = event_days.get(day, 0) + 1
        event_symbols[event["instrument"]] = event_symbols.get(event["instrument"], 0) + 1
    equity = peak = drawdown = 0.0
    for event, arm in closed:
        pnl = arm["netBeforeFundingUSDT"]
        day = datetime.fromtimestamp(arm["exitAt"]/1000, timezone.utc).date().isoformat()
        daily[day] = daily.get(day, 0) + pnl
        symbols[event["instrument"]] = symbols.get(event["instrument"], 0) + pnl
        equity += pnl
        peak = max(peak, equity)
        drawdown = max(drawdown, peak-equity)
    top = sorted(symbols, key=lambda s: (-symbols[s], s))[:2]
    return dict(total=len(arms), statuses=statuses, reasons=reasons,
                quoteUnavailable=sum(bool(a.get("quoteUnavailable")) for _, a in arms),
                stopQuoteUnavailable=sum(bool(a.get("stopQuoteUnavailable")) for _, a in arms),
                pendingStops=sum(bool(a.get("stopPending")) and a["status"] == "open" for _, a in arms),
                coverageUnavailable=sum(bool(a.get("coverageUnavailable")) for _, a in arms),
                backfilled=sum(bool(e.get("backfilled")) for e, _ in arms),
                eventCountsByDetectionDay=event_days, eventCountsBySymbol=event_symbols,
                closed=len(closed), open=sum(a.get("status") == "open" for _, a in arms),
                unknown=sum(a.get("status") == "unknown" for _, a in arms),
                grossUSDT=sum(a["grossUSDT"] for _, a in closed),
                feesUSDT=sum(a["feesUSDT"] for _, a in closed),
                impactUSDT=sum(a["impactUSDT"] for _, a in closed),
                netBeforeFundingUSDT=equity, funding="unknown",
                realizedOnlyMaxDrawdownUSDT=drawdown, daily=daily, symbols=symbols,
                topTwoSymbols=top, leaveTopTwoOutUSDT=equity-sum(symbols[s] for s in top),
                returnOnCapitalPct=100*equity/PROTOCOL["capitalUSDT"] if account else None,
                capacitySkipped=sum(e[name].get("account") == "capacity" for e in events))


def observe(previous, new_alerts, scan_end, scan_errors, book, read, clock=None,
            published_at=None, exits_only=False, sleeper=None):
    """Advance only with information received now; all state is returned for atomic publication."""
    clock = clock or (lambda: int(time.time()*1000))
    sleeper = sleeper or time.sleep
    now = clock()
    state = register(previous, now)
    if state["status"] != "registered":
        return state
    if "publishedAt" not in state and previous is not None and published_at is not None:
        state["publishedAt"] = published_at
    proof = state.get("publishedAt")
    if proof is not None and (not isinstance(proof, int) or
            not state["registeredAt"]//1000*1000 <= proof < PROTOCOL["start"] or proof > now):
        raise ValueError("invalid short radar comparison publication proof")
    if now >= PROTOCOL["start"] and proof is None:
        raise ValueError("short radar comparison not proven published before start")
    events = state["events"]
    seen = {e["id"] for e in events}
    for alert in sorted(new_alerts, key=lambda a: (a["detectedAt"], a["instrument"], a["closedAt"])):
        detected = alert["detectedAt"]
        key = alert["instrument"] + ":" + str(alert["closedAt"])
        if PROTOCOL["start"] <= detected < PROTOCOL["end"] and key not in seen:
            events.append(dict(id=key, instrument=alert["instrument"], closedAt=alert["closedAt"],
                               detectedAt=detected, brokenLow=alert["brokenLow"],
                               backfilled=detected-alert["closedAt"] >= BAR,
                               immediate={"status": "waiting"}, retest={"status": "waiting"}))
            seen.add(key)
    coverage = state["coverage"]
    if (scan_end is not None and PROTOCOL["start"] <= scan_end <= PROTOCOL["end"]
            and (not coverage or scan_end >= coverage[-1]["close"])):
        last_close = coverage[-1]["close"] if coverage else PROTOCOL["start"]-BAR
        if scan_end > last_close + BAR:
            coverage.append(dict(close=scan_end-BAR, gapAfter=last_close))
        record = dict(close=scan_end, errors=copy.deepcopy(scan_errors))
        if not coverage or coverage[-1] != record:
            coverage.append(record)
    elif scan_end is not None and scan_end > PROTOCOL["end"]:
        last_close = coverage[-1]["close"] if coverage else PROTOCOL["start"]-BAR
        if last_close < PROTOCOL["end"]:
            coverage.append(dict(close=PROTOCOL["end"], gapAfter=last_close))

    # Exits are processed first, so positions closing at this sample free capacity.
    quotes = {}
    def quote_for(symbol, minimum, fresh=False):
        if fresh or symbol not in quotes or (quotes[symbol] and quotes[symbol]["at"] < minimum):
            try:
                quotes[symbol] = book(symbol, minimum)
            except Exception:
                quotes[symbol] = None
        quote = quotes[symbol]
        return quote if quote and _valid_quote(quote, minimum, clock()) else None

    def entry_quote(symbol, minimum, deadline, arm):
        for attempt in range(PROTOCOL["entryQuoteAttempts"]):
            decision = clock()
            if decision > deadline:
                break
            arm["quoteAttempts"] = arm.get("quoteAttempts", 0) + 1
            quote = quote_for(symbol, max(minimum, decision), fresh=True)
            if quote and quote["observedAt"] <= deadline:
                return quote
            arm["quoteUnavailable"] = True
            remaining = deadline-clock()
            if attempt+1 < PROTOCOL["entryQuoteAttempts"] and remaining > 0:
                sleeper(min(PROTOCOL["entryRetryDelayMs"], remaining)/1000)
        return None

    def enter(event, name, quote):
        _enter(state, event, name, quote)
        arm = event[name]
        if quote["ask"] * (1+PROTOCOL["impactPerSide"]) < arm["entryPrice"] * (1+PROTOCOL["stopPct"]):
            return
        arm.update(stopPending=True, entrySpreadStopObservedAt=quote["observedAt"])
        minimum = max(arm["entryAt"]+1, clock())
        post_entry = quote_for(event["instrument"], minimum, fresh=True)
        deadline = arm["entryAt"] + BAR + PROTOCOL["exitGraceMs"]
        if post_entry and post_entry["observedAt"] <= deadline:
            _finish(arm, post_entry, "entrySpreadStop")
            arm.pop("stopPending")
        else:
            arm["stopQuoteUnavailable"] = True
            if clock() > deadline:
                arm.update(status="unknown", reason="exit quote deadline missed")

    for event in events:
        for name in ("immediate", "retest"):
            arm = event[name]
            if arm["status"] != "open":
                continue
            now = clock()
            due = arm["entryAt"] + BAR
            deadline = due + PROTOCOL["exitGraceMs"]
            if now > deadline:
                arm.update(status="unknown", reason="exit quote deadline missed")
                continue
            quote = quote_for(event["instrument"], arm["entryAt"]+1)
            if quote and quote["observedAt"] <= deadline:
                if arm.get("stopPending"):
                    _finish(arm, quote, "entrySpreadStop")
                    arm.pop("stopPending")
                elif quote["ask"] * (1+PROTOCOL["impactPerSide"]) >= arm["entryPrice"] * (1+PROTOCOL["stopPct"]):
                    _finish(arm, quote, "sampledStop")
                elif quote["observedAt"] >= due and quote["at"] >= due:
                    _finish(arm, quote, "hold")

    for event in ([] if exits_only else sorted(events, key=lambda e: (e["detectedAt"], e["id"]))):
        now = clock()
        immediate = event["immediate"]
        if immediate["status"] == "waiting":
            deadline = event["detectedAt"] + PROTOCOL["entryWindowMs"]
            decision = clock()
            if decision > deadline:
                immediate.update(status="skipped", reason="entry quote deadline missed")
            else:
                quote = entry_quote(event["instrument"], event["detectedAt"], deadline, immediate)
                if quote:
                    enter(event, "immediate", quote)
                elif clock() > deadline:
                    immediate.update(status="skipped", reason="entry quote deadline missed")
        retest = event["retest"]
        if retest["status"] != "waiting":
            continue
        first = ((event["detectedAt"] + BAR-1)//BAR)*BAR
        limit = event["detectedAt"] + PROTOCOL["retestWindowMs"]
        last = min(now, limit)//BAR*BAR
        if "signalAt" not in retest and last > first:
            try:
                rows = read("market/history-candles", instId=event["instrument"], bar="15m", limit=100)
                bars = {int(r[0]): r for r in rows if r[-1] == "1"
                        and first <= int(r[0]) and int(r[0])+BAR <= last}
                for t in range(first, last, BAR):
                    if t not in bars:
                        raise ValueError("missing retest candle")
                    high, close = float(bars[t][2]), float(bars[t][4])
                    if not all(math.isfinite(x) and x > 0 for x in (high, close)):
                        raise ValueError("invalid retest candle")
                    if high >= event["brokenLow"] > close:
                        retest["signalAt"] = t+BAR
                        break
                retest.pop("coverageUnavailable", None)
            except Exception:
                retest["coverageUnavailable"] = True
        if "signalAt" in retest:
            deadline = retest["signalAt"] + PROTOCOL["entryWindowMs"]
            decision = clock()
            if decision > deadline:
                retest.update(status="skipped", reason="retest quote deadline missed")
            else:
                quote = entry_quote(event["instrument"], max(event["detectedAt"], retest["signalAt"]),
                                    deadline, retest)
                if quote:
                    enter(event, "retest", quote)
                elif clock() > deadline:
                    retest.update(status="skipped", reason="retest quote deadline missed")
        elif now >= limit:
            retest.update(status="unknown" if retest.get("coverageUnavailable") else "skipped",
                          reason="retest coverage incomplete" if retest.get("coverageUnavailable") else "no retest")
    state["asOf"] = clock()
    state["summary"] = {name: {"events": _summary(events, name),
                               "account": _summary(events, name, True)}
                        for name in ("immediate", "retest")}
    paired = [e for e in events if e["immediate"]["status"] == "closed"
              and e["retest"]["status"] == "closed"]
    state["summary"]["pairedCompletedEvents"] = {
        "count": len(paired),
        "immediateNetBeforeFundingUSDT": sum(e["immediate"]["netBeforeFundingUSDT"] for e in paired),
        "retestNetBeforeFundingUSDT": sum(e["retest"]["netBeforeFundingUSDT"] for e in paired),
        "differenceRetestMinusImmediateUSDT": sum(
            e["retest"]["netBeforeFundingUSDT"]-e["immediate"]["netBeforeFundingUSDT"] for e in paired)}
    return state

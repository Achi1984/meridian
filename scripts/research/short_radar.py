"""Meridian read-only OKX breakdown radar; report confirmed bars and incomplete coverage."""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from math import isfinite
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from okx_rejection_paper import read
from short_radar_comparison import observe as observe_short_comparison
from short_radar_comparison import next_exit_wake
import daytrader_tp1_shadow as tp1_shadow

BAR = 900_000


def universe():
    active = {r["instId"] for r in read("public/instruments", instType="SWAP")
              if r["state"] == "live" and r["ctType"] == "linear" and r["settleCcy"] == "USDT"}
    losses = []
    tickers = read("market/tickers", instType="SWAP")
    received = int(time.time()*1000)
    for row in tickers:
        symbol = row["instId"]
        if symbol not in active or not row["open24h"] or not row["last"]:
            continue
        opening, last = float(row["open24h"]), float(row["last"])
        if 0 < last < opening and -2000 <= received - int(row["ts"]) < 180_000:
            losses.append((last / opening, symbol))
    if not losses:
        raise ValueError("No current loss ranking available")
    return sorted({"WLFI-USDT-SWAP", *(s for _, s in sorted(losses)[:20])})


def scan(symbol, first, end):
    bars = {}
    cursor = end
    while cursor > first - 96 * BAR:
        rows = read("market/history-candles", instId=symbol, bar="15m", after=cursor, limit=100)
        if not rows:
            break
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            raise ValueError("pagination stalled")
        cursor = oldest
        for row in rows:
            if row[-1] == "1":
                low, close, vol = map(float, (row[3], row[4], row[5]))
                if not all(map(isfinite,(low, close, vol))) or not 0 < low <= close or vol < 0:
                    raise ValueError("invalid candle")
                bars[int(row[0])] = low, close, vol
    alerts = []
    for t in range(first, end, BAR):
        history = [bars[t-i*BAR] for i in range(1,97)]
        base = median(v for _,_,v in history)
        _, close, vol = bars[t]
        if base > 0 and close < min(low for low,_,_ in history) and vol >= 2 * base:
            alerts.append(dict(instrument=symbol, closedAt=t+BAR, close=close, brokenLow=min(low for low,_,_ in history), detectedAt=int(time.time()*1000), volumeMultiple=round(vol/base,2)))
    return alerts


def book_from_row(row, minimum):
    stamp = int(row["ts"])
    received = int(time.time()*1000)
    bid, ask = float(row["bids"][0][0]), float(row["asks"][0][0])
    if not (minimum <= stamp <= received + 2000 and received-stamp <= 10000 and 0 < bid <= ask):
        raise ValueError("no fresh post-detection book")
    quote = dict(at=stamp, observedAt=received, bid=bid, ask=ask)
    for side in ("bid", "ask"):
        level = row[side + "s"][0]
        if len(level) > 1:
            try:
                size = float(level[1])
            except (TypeError, ValueError, OverflowError):
                continue
            if isfinite(size) and size >= 0:
                quote[side + "SizeContracts"] = size
    return quote


def book(symbol, minimum):
    row = read("market/books", instId=symbol, sz=1)[0]
    return book_from_row(row, minimum)


def short_comparison_book(symbol, minimum):
    url = "https://www.okx.com/api/v5/market/books?" + urlencode(dict(instId=symbol, sz=1))
    with urlopen(Request(url, headers={"User-Agent": "Meridian-paper/1"}), timeout=2) as reply:
        result = json.load(reply)
    if result["code"] != "0":
        raise ValueError(result["code"])
    return book_from_row(result["data"][0], minimum)


def measure(symbol, alerts):
    active = [a for a in alerts if "detectedAt" in a and not a.get("complete")]
    if not active:
        return
    now = int(time.time()*1000)
    for a in active:
        if now-a["detectedAt"] > 9*3600000:
            a.update(complete=True, coverageExpired=True)
    active = [a for a in active if not a.get("complete")]
    if not active:
        return
    minute = 60_000
    minute_bars = {}
    existing = [arm["entry"]["observedAt"] for a in active for arm in
                (a.get("direct",{}),a.get("retest",{})) if "entry" in arm and "240" not in arm.get("minutes",{})]
    cursor = now//minute*minute
    while existing and cursor > min(existing)//minute*minute:
        rows = read("market/history-candles", instId=symbol, bar="1m", after=cursor, limit=100)
        if not rows:
            break
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            raise ValueError("minute pagination stalled")
        minute_bars.update({int(r[0]):tuple(map(float,r[1:5])) for r in rows if r[-1]=="1"})
        cursor = oldest
    for a in active:
        # These legacy horizons still mature for entries sampled before the archive.
        direct = a.get("direct", {})
        retest = a.get("retest", {})
        for arm in (direct,retest):
            if "entry" not in arm:
                continue
            entry = arm["entry"]
            first = (entry["observedAt"]+minute-1)//minute*minute
            for count in (1,4,16):
                key = str(count*15)
                outcomes = arm.setdefault("minutes", {})
                if key in outcomes:
                    continue
                # First minute close at or after the nominal horizon.
                times = list(range(first,first+count*BAR,minute))
                if not all(t in minute_bars for t in times) or first-minute not in minute_bars:
                    continue
                price = entry["bid"]
                high = max(minute_bars[t][1] for t in times)
                close = minute_bars[times[-1]][3]
                stop = price*1.01
                stopped = next((t for t in times if minute_bars[t][1]>=stop),None)
                exit_price = close if stopped is None else max(stop,minute_bars[stopped][0])
                size = 100/price
                ambiguous = first > entry["observedAt"] and minute_bars[first-minute][1] >= stop
                outcomes[key] = dict(endAt=times[-1]+minute, close=close,
                    shortMovePct=100*(1-close/price), adversePct=max(0,100*(high/price-1)),
                    entryMinuteAmbiguous=ambiguous, stopped=None if ambiguous else stopped is not None,
                    modelPnlBeforeFundingUSDT=None if ambiguous else size*((price-exit_price)-.0008*(price+exit_price)))
        a["complete"] = all("entry" not in arm or "240" in arm.get("minutes", {})
                            for arm in (direct, retest))


DAY_MOVE_PCT = 1.5
DAY_VOLUME_MULTIPLE = 1.5
DAY_MIN_CONFIRMATIONS = 4
PANEL = ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK")


def hour_pressure(coin, end):
    rows = read("market/history-candles", instId=coin+"-USDT-SWAP",
                bar="15m", after=end, limit=100)
    confirmed = {int(r[0]): r for r in rows if r[-1] == "1"}
    bars = [confirmed[end-i*BAR] for i in range(84, 0, -1)]
    pressure = pressure_from_bars(bars)
    if coin == "BTC":
        highs = [float(row[2]) for row in bars]
        hourly_highs = [max(highs[start:start+4]) for start in (-13,-9,-5)]
        pressure.update(decliningHighs=hourly_highs[0] > hourly_highs[1] > hourly_highs[2],
                        ceiling=hourly_highs[-1], high=highs[-1], priorLow=min(float(row[3]) for row in bars[-5:-1]))
        turnover = median(float(row[7]) for row in bars[-21:-1])
        pressure.update(close=float(bars[-1][4]), previous=float(bars[-2][4]),
                        renewedVolume=turnover > 0 and float(bars[-1][7]) >= 1.5*turnover)
    return pressure


def pressure_from_bars(bars):
    volumes = [float(r[7]) for r in bars]  # OKX quote-currency turnover
    start, last = float(bars[-5][4]), float(bars[-1][4])
    if not all(isfinite(v) and v >= 0 for v in volumes) or not all(
            isfinite(p) and p > 0 for p in (start, last)):
        raise ValueError("invalid market data")
    baseline = median(sum(volumes[i:i+4]) for i in range(0, 80, 4))
    if baseline <= 0:
        raise ValueError("missing volume baseline")
    change = (last/start-1)*100
    multiple = sum(volumes[-4:])/baseline
    return dict(changePct=change, volumeMultiple=multiple,
                buying=change >= DAY_MOVE_PCT and multiple >= DAY_VOLUME_MULTIPLE,
                selling=change <= -DAY_MOVE_PCT and multiple >= DAY_VOLUME_MULTIPLE)


# Fractions refer to the original BTC quantity. All triggers use sampled exit quotes.
DAY_FEE = tp1_shadow.FEE
DAY_NOTIONAL = 100
DAY_QUOTE_JOURNAL_LIMIT = 512


def day_exit(bot, pos, fraction, price, stamp, reason):
    quantity = pos["quantity"] * fraction
    entry = pos["entry"]
    sign = 1 if pos["side"] == "long" else -1
    pnl = quantity * (sign*(price-entry) - DAY_FEE*(entry+price))
    fill = dict(at=stamp, price=price, fraction=fraction, reason=reason, pnlBeforeFundingUSDT=pnl)
    if reason == "stop":
        fill["activeStopPrice"] = pos["stop"]
        fill["grossStopGapUSDT"] = quantity * sign * (pos["stop"] - price)
    pos["fills"].append(fill)
    bot["realizedBeforeFundingUSDT"] += pnl
    pos["remaining"] = round(pos["remaining"]-fraction, 8)
    if not pos["remaining"]:
        bot["closedCount"] += 1
        bot["trades"] = (bot.get("trades", [])+[pos])[-100:]
        del bot["position"]


def daytrader_quote_journal(bot, end, quote, decision, position_id=None, reason=None,
                            error_type=None):
    journal = bot.get("decisionQuoteJournal")
    if journal is None:
        journal = dict(version=1, retentionLimit=DAY_QUOTE_JOURNAL_LIMIT, records=[],
                       totalRecords=0, droppedRecords=0, duplicateObservations=0,
                       retries=0, migratedFrom="legacy_daytrader_state")
        bot["decisionQuoteJournal"] = journal
    if not isinstance(journal, dict) or journal.get("version") != 1:
        bot["decisionQuoteJournalError"] = "unsupported_version"
        return
    records = journal.get("records")
    if not isinstance(records, list):
        bot["decisionQuoteJournalError"] = "invalid_records"
        return
    journal.setdefault("retentionLimit", DAY_QUOTE_JOURNAL_LIMIT)
    total = journal.get("totalRecords")
    dropped = journal.get("droppedRecords")
    valid_total = isinstance(total, int) and not isinstance(total, bool) and total >= 0
    valid_dropped = isinstance(dropped, int) and not isinstance(dropped, bool) and dropped >= 0
    if valid_total:
        total = max(total, len(records))
        dropped = total-len(records)
    elif valid_dropped:
        total = len(records)+dropped
    else:
        total, dropped = len(records), 0
    counters = dict(totalRecords=total, droppedRecords=dropped)
    for key in ("duplicateObservations", "retries"):
        value = journal.get(key, 0)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            value = 0
        counters[key] = value
    journal.update(counters)
    previous_bar = journal.get("lastDecisionBar")
    if (not isinstance(previous_bar, int) or isinstance(previous_bar, bool)
            or previous_bar < 0):
        previous_bar = next((row.get("decisionBar") for row in reversed(records)
                             if isinstance(row, dict)
                             and isinstance(row.get("decisionBar"), int)
                             and not isinstance(row.get("decisionBar"), bool)
                             and row.get("decisionBar") >= 0), None)
    prior_attempts = [row for row in records if isinstance(row, dict)
                      and row.get("decisionBar") == end]
    attempt = len(prior_attempts) + 1
    retry_of = prior_attempts[-1].get("id") if prior_attempts else None
    duplicate = None
    if quote:
        duplicate = next((row for row in reversed(records) if isinstance(row, dict)
                          and row.get("quoteStatus") == "available"
                          and row.get("exchangeAt") == quote["at"]
                          and row.get("bid") == quote["bid"]
                          and row.get("ask") == quote["ask"]), None)
    gap = None
    if previous_bar is not None and end > previous_bar + BAR:
        gap = dict(afterDecisionBar=previous_bar, beforeDecisionBar=end,
                   missedBars=max(0, (end-previous_bar)//BAR-1))
    total = counters["totalRecords"] + 1
    row = dict(id="BTC-USDT-SWAP:"+str(end)+":"+str(total),
               exchange="OKX", instrument="BTC-USDT-SWAP", decisionBar=end,
               quoteStatus="available" if quote else "unavailable",
               decision=decision, positionId=position_id, attempt=attempt,
               retryOf=retry_of, duplicateObservation=duplicate is not None,
               duplicateOf=duplicate.get("id") if duplicate else None, gapBefore=gap)
    if quote:
        row.update(exchangeAt=quote["at"], observedAt=quote["observedAt"],
                   bid=quote["bid"], ask=quote["ask"])
    if reason is not None:
        row["reason"] = reason
    if error_type is not None:
        row["errorType"] = error_type
    records.append(row)
    limit = journal["retentionLimit"]
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        limit = DAY_QUOTE_JOURNAL_LIMIT
    limit = min(limit, DAY_QUOTE_JOURNAL_LIMIT)
    journal["retentionLimit"] = limit
    removed = max(0, len(records)-limit)
    if removed:
        del records[:removed]
    journal["totalRecords"] = total
    journal["droppedRecords"] = counters["droppedRecords"] + removed
    journal["duplicateObservations"] = counters["duplicateObservations"] + int(duplicate is not None)
    journal["retries"] = counters["retries"] + int(retry_of is not None)
    journal["lastDecisionBar"] = end
    bot.pop("decisionQuoteJournalError", None)


def daytrader(bot, direction, end):
    bot.setdefault("realizedBeforeFundingUSDT", 0)
    bot.setdefault("closedCount", 0)
    bot["signal"] = direction
    if direction != "unknown" and direction != bot.get("episode"):
        bot.update(episode=direction, entered=False)
    pos = bot.get("position")
    if not pos and (direction not in ("long", "short") or bot.get("entered")):
        return
    try:
        quote = book("BTC-USDT-SWAP", end)
    except Exception as exc:
        bot["quoteStatus"] = "unavailable"
        position_id = None
        if pos:
            position_id = "BTC-USDT-SWAP:"+str(pos["signalClose"])+":"+str(pos["observedAt"])
        daytrader_quote_journal(
            bot, end, None, "position_unavailable" if pos else "entry_unavailable",
            position_id, error_type=type(exc).__name__)
        return
    bot["quoteStatus"] = "available"
    position_id = ("BTC-USDT-SWAP:"+str(pos["signalClose"])+":"+str(pos["observedAt"])
                   if pos else None)
    fills_before = len(pos.get("fills", [])) if pos else 0
    apply_day_quote(bot, direction, end, quote)
    updated = bot.get("position")
    if pos is None:
        if updated:
            decision = "entry"
            position_id = "BTC-USDT-SWAP:"+str(updated["signalClose"])+":"+str(updated["observedAt"])
            reason = "signal"
        else:
            decision, reason = "no_entry", "entry_quote_outside_bar"
    elif len(pos.get("fills", [])) > fills_before:
        fill = pos["fills"][-1]
        decision = "exit" if updated is None else "partial_exit"
        reason = fill["reason"]
        if reason == "stop":
            side = "bid" if pos["side"] == "long" else "ask"
            fill["stopQuote"] = dict(decisionBar=end, exchangeAt=quote["at"],
                                     observedAt=quote["observedAt"], bid=quote["bid"],
                                     ask=quote["ask"], executableSide=side,
                                     bestLevelContracts=quote.get(side + "SizeContracts"),
                                     remainingBTC=pos["quantity"] * fill["fraction"])
    else:
        decision, reason = "hold", None
    daytrader_quote_journal(bot, end, quote, decision, position_id, reason)


def mark_day_position(pos, sign, price, stamp):
    entry = pos["entry"]
    pos.update(markAt=stamp, markPrice=price, openPnlBeforeFundingUSDT=
               pos["quantity"]*pos["remaining"]*(sign*(price-entry)-DAY_FEE*(entry+price)))


def apply_day_quote(bot, direction, end, quote):
    pos = bot.get("position")
    stamp = quote["observedAt"]
    if not pos:
        if stamp-end >= BAR:
            return
        sign = 1 if direction == "long" else -1
        entry = quote["ask"] if sign == 1 else quote["bid"]
        bot.update(entered=True, position=dict(side=direction, entry=entry,
                   signalClose=end, observedAt=stamp, quantity=DAY_NOTIONAL/entry,
                   remaining=1.0, stop=entry*(1-sign*0.01), fills=[]))
        exit_price = quote["bid"] if sign == 1 else quote["ask"]
        mark_day_position(bot["position"], sign, exit_price, stamp)
        return
    sign = 1 if pos["side"] == "long" else -1
    price = quote["bid"] if sign == 1 else quote["ask"]
    entry = pos["entry"]
    if sign*(price-pos["stop"]) <= 0:
        day_exit(bot, pos, pos["remaining"], price, stamp, "stop")
        return
    if stamp-pos["observedAt"] >= 16*BAR:
        day_exit(bot, pos, pos["remaining"], price, stamp, "timeout")
        return
    for stage, (move, fraction) in enumerate(((0.01, 0.4), (0.02, 0.3))):
        if len(pos["fills"]) == stage and sign*(price-entry*(1+sign*move)) >= 0:
            day_exit(bot, pos, fraction, price, stamp, "tp"+str(stage+1))
    if pos["fills"]:
        breakeven = entry*(1+sign*DAY_FEE)/(1-sign*DAY_FEE)
        stops = [pos["stop"], breakeven]
        if len(pos["fills"]) == 2:
            stops.append(price*(1-sign*0.01))
        pos["stop"] = max(stops) if sign == 1 else min(stops)
    mark_day_position(pos, sign, price, stamp)


def update_open_slow_short(arm, end, quote):
    if end <= arm.get("cursor", -1):
        return
    arm["cursor"] = end
    if not quote:
        return
    pos = arm["position"]
    price, stamp = quote["ask"], quote["observedAt"]
    reason = ("stop" if price >= pos["stop"] else "target" if price <= pos["target"]
              else "timeout" if stamp-pos["observedAt"] >= 16*BAR else None)
    if reason:
        day_exit(arm, pos, 1, price, stamp, reason)
    else:
        pos.update(markAt=stamp, markPrice=price, openPnlBeforeFundingUSDT=
                   pos["quantity"]*(pos["entry"]-price-DAY_FEE*(pos["entry"]+price)))


def compare_entries(state, end, direction, btc):
    """Keep the BTC quote journal and run existing comparison positions to exit."""
    study = state.setdefault("entryComparison", {})
    previous = study.get("cursor")
    if previous is not None and end <= previous:
        return
    journal = study.setdefault("journal", [])
    if previous is not None and end > previous + BAR:
        journal.append(dict(status="missed", first=previous+BAR, last=end-BAR))
    study["cursor"] = end
    decided = int(time.time()*1000)
    try:
        quote = book("BTC-USDT-SWAP", max(end, decided - 10_000))
    except Exception:
        quote = None
    slow = study.get("slowShort", {})
    if slow.get("position"):
        update_open_slow_short(slow, end, quote if quote and quote["at"] >= decided else None)
    record = dict(close=end, decidedAt=decided, breadth=direction, btc=btc, quote=quote)
    journal.append(record)
    del journal[:-672]
    for name in ("breadth", "pullback"):
        arm = study.get(name, {})
        position = arm.get("position")
        if quote and position:
            apply_day_quote(arm, position["side"], end, quote)


def observe_volume_filter(state, end, panel):
    """Count complete panel closes. Retries may fill in the most recent incomplete close."""
    if end % BAR:
        return
    study = state.get("volumeFilterStudy")
    if study is None:
        study = state["volumeFilterStudy"] = dict(
            startClose=end, lastClose=end, lastComplete=None, completeBars=0,
            incompleteBars=1, missedBars=0,
            long=dict(eligible=0, blocked=0, nearMiss=0),
            short=dict(eligible=0, blocked=0, nearMiss=0))
    if end < study["lastClose"] or end == study["lastComplete"]:
        return
    if end > study["lastClose"]:
        study["missedBars"] += (end-study["lastClose"])//BAR - 1
        study["incompleteBars"] += 1
        study["lastClose"] = end

    btc = panel.get("BTC", {})
    change, volume = btc.get("changePct"), btc.get("volumeMultiple")
    if any(type(value) not in (int, float) or not isfinite(value) for value in (change, volume)):
        return
    if volume < 0 or any(type(panel.get(coin, {}).get(flag)) is not bool
                         for coin in PANEL[1:] for flag in ("selling", "buying")):
        return
    study["lastComplete"] = end
    study["completeBars"] += 1
    study["incompleteBars"] -= 1
    if abs(change) < DAY_MOVE_PCT:
        return
    side, flag = ("long", "buying") if change > 0 else ("short", "selling")
    if sum(panel[coin][flag] for coin in PANEL[1:]) < DAY_MIN_CONFIRMATIONS:
        return
    counts = study[side]
    counts["eligible"] += 1
    if volume < DAY_VOLUME_MULTIPLE:
        counts["blocked"] += 1
        if volume >= 1.25:
            counts["nearMiss"] += 1


def market_trend(state, end):
    observations, missing = {}, []
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {coin:pool.submit(hour_pressure, coin, end) for coin in PANEL}
        for coin, job in jobs.items():
            try:
                observations[coin] = job.result()
            except Exception:
                missing.append(coin)
    previous_close = state.get("closedAt")
    if previous_close is not None and end > previous_close:
        skipped = max(0, (end-previous_close)//BAR-1)
        state["lastMissedIntervals"] = skipped
        state["missedIntervals"] = state.get("missedIntervals", 0)+skipped
        if skipped:
            state["lastScanGap"] = dict(after=previous_close, before=end, missed=skipped)
    state.update(closedAt=end, panel=observations, missing=missing)
    active = None if missing else (observations["BTC"]["selling"] and
        sum(observations[c]["selling"] for c in PANEL[1:]) >= DAY_MIN_CONFIRMATIONS)
    direction = "unknown"
    if not missing:
        direction = "neutral"
        if active:
            direction = "short"
        elif observations["BTC"]["buying"] and sum(observations[c]["buying"] for c in PANEL[1:]) >= DAY_MIN_CONFIRMATIONS:
            direction = "long"
    observe_volume_filter(state, end, observations)
    compare_entries(state, end, direction, observations.get("BTC"))
    bot = state.setdefault("daytrader", {})
    old_position = bot.get("position")
    try:
        shadow_registered = tp1_shadow.register(bot, int(time.time()*1000))
        bot.pop("tp1ShadowError", None)
    except Exception as exc:
        shadow_registered = False
        bot["tp1ShadowError"] = type(exc).__name__
    try:
        daytrader(bot, direction, end)
    finally:
        primary_decision_at = int(time.time()*1000)
        try:
            if "tp1ShadowError" not in bot:
                tp1_shadow.miss_overdue(bot, primary_decision_at)
        except Exception as exc:
            bot["tp1ShadowError"] = type(exc).__name__
    try:
        if "tp1ShadowError" not in bot:
            tp1_shadow.after_primary(bot, old_position, shadow_registered, primary_decision_at)
    except Exception as exc:
        bot["tp1ShadowError"] = type(exc).__name__
    state["signal"] = active
    if active is False:
        state["enteredThisEpisode"] = False
    position = state.get("position")
    if not position:
        return state
    try:
        quote = book("BTC-USDT-SWAP", end)
    except Exception:
        state["quoteStatus"] = "unavailable"
        return state
    state["quoteStatus"] = "available"
    stamp = quote["observedAt"]
    entry, ask = position["bid"], quote["ask"]
    pnl = 100*((entry-ask)-0.0008*(entry+ask))/entry
    position.update(markAt=stamp, markPnlBeforeFundingUSDT=pnl)
    reason = None
    if ask >= entry*1.01:
        reason = "stop"
    elif ask <= entry*0.97:
        reason = "target"
    elif stamp-position["observedAt"] >= 16*BAR:
        reason = "timeout"
    if reason:
        trade = dict(**position, exitAsk=ask, exitReason=reason)
        state["trades"] = (state.get("trades", [])+[trade])[-100:]
        state["closedCount"] = state.get("closedCount", 0)+1
        state["realizedBeforeFundingUSDT"] = state.get("realizedBeforeFundingUSDT", 0)+pnl
        state.pop("position")
    return state


def advance_short_comparison(result, previous, new_alerts, end, errors, exits_only=False):
    result.pop("shortComparisonError", None)
    result.pop("shortComparisonPending", None)
    if "shortComparisonRegistration" in previous:
        result["shortComparisonRegistration"] = previous["shortComparisonRegistration"]
    pending = {(a["instrument"], a["closedAt"]): a
               for a in previous.get("shortComparisonPending", [])}
    for alert in new_alerts:
        pending.setdefault((alert["instrument"], alert["closedAt"]), alert)
    try:
        old_study = previous.get("shortComparison")
        marker = previous.get("shortComparisonRegistration")
        if marker is not None and (not old_study or
                marker != {"registeredAt": old_study.get("registeredAt"),
                           "protocol": old_study.get("protocol")}):
            raise ValueError("short radar comparison registration missing or changed")
        if old_study and old_study.get("status") == "registered" and marker is None:
            raise ValueError("short radar comparison registration marker missing")
        if old_study is None and not previous:
            result["shortComparison"] = {
                "status": "unregistered", "reason": "previous radar state missing"}
            result["shortComparisonPending"] = list(pending.values())
            return
        published = os.environ.get("SHORT_COMPARISON_PRIOR_PUBLISHED_MS")
        result["shortComparison"] = observe_short_comparison(
            old_study, [] if exits_only else list(pending.values()), end, errors,
            short_comparison_book, read,
            published_at=int(published) if published else None, exits_only=exits_only)
        if result["shortComparison"]["status"] == "registered":
            result["shortComparisonRegistration"] = {
                "registeredAt": result["shortComparison"]["registeredAt"],
                "protocol": result["shortComparison"]["protocol"]}
        if exits_only and "shortComparisonPending" in previous:
            result["shortComparisonPending"] = previous["shortComparisonPending"]
        elif result["shortComparison"]["status"] != "registered":
            result["shortComparisonPending"] = list(pending.values())
    except Exception as exc:
        # Preserve the last published study and keep the existing radar operational.
        if "shortComparison" in previous:
            result["shortComparison"] = previous["shortComparison"]
        result["shortComparisonPending"] = (
            previous.get("shortComparisonPending", []) if exits_only else list(pending.values()))
        result["shortComparisonError"] = type(exc).__name__


def report(previous):
    now = int(time.time()*1000)
    end = now//BAR*BAR
    trend = market_trend(previous.get("marketTrend", {}), end)
    policy = dict(active=["marketTrend.daytrader"], otherPaperEntries="archived",
                  since=previous.get("entryPolicy", {}).get("since", now))
    try:
        symbols = universe()
    except Exception as exc:
        result = dict(previous, asOf=now, marketTrend=trend, entryPolicy=policy, universeError=type(exc).__name__)
        advance_short_comparison(result, previous, [], end, {"universe": type(exc).__name__}, exits_only=True)
        return result
    cursors = previous.get("cursors", {})
    alerts = {(a["instrument"],a["closedAt"]):a for a in previous.get("alerts", [])
              if a["closedAt"] > end-30*96*BAR}
    errors = {}
    def check(symbol):
        first = max(end-96*BAR, min(cursors.get(symbol,end-4*BAR),end))
        return scan(symbol,first,end)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {s:pool.submit(check,s) for s in symbols}
        for symbol, job in jobs.items():
            try:
                for a in job.result():
                    key = (symbol, a["closedAt"])
                    if key not in alerts:
                        alerts[key] = a
                cursors[symbol] = end
            except Exception as exc:
                errors[symbol] = type(exc).__name__
    pending = {}
    for alert in alerts.values():
        if "detectedAt" in alert and not alert.get("complete"):
            pending.setdefault(alert["instrument"], []).append(alert)
    outcome_errors = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {symbol:pool.submit(measure,symbol,group) for symbol,group in pending.items()}
        for symbol,job in jobs.items():
            try:
                job.result()
            except Exception as exc:
                outcome_errors[symbol] = type(exc).__name__
    result = dict(marketTrend=trend, entryPolicy=policy, outcomeUnavailable=outcome_errors, asOf=now, symbols=symbols, cursors={s:cursors[s] for s in symbols if s in cursors},
                  unavailable=errors, alerts=sorted(alerts.values(),key=lambda a:a["closedAt"]))
    advance_short_comparison(result, previous, [], end, errors, exits_only=True)
    return result


def observe_tp1_shadow(result):
    bot = result.get("marketTrend", {}).get("daytrader", {})
    try:
        tp1_shadow.observe(bot, short_comparison_book)
    except Exception as exc:
        bot["tp1ShadowError"] = type(exc).__name__


if __name__ == "__main__":
    path = Path("prior.json")
    previous = json.loads(path.read_text()) if path.exists() else {}
    if len(sys.argv) == 4 and sys.argv[1] == "--next-exit-wake":
        wake = next_exit_wake(previous.get("shortComparison", {}),
                              int(sys.argv[2]), int(sys.argv[3]))
        print("" if wake is None else wake)
        sys.exit(0)
    if len(sys.argv) == 4 and sys.argv[1] == "--next-shadow-wake":
        study = previous.get("marketTrend", {}).get("daytrader", {}).get("tp1ShadowStudy", {})
        wake = tp1_shadow.next_wake(study, int(sys.argv[2]), int(sys.argv[3]))
        print("" if wake is None else wake)
        sys.exit(0)
    if sys.argv[1:] == ["--shadow-exits-only"]:
        observe_tp1_shadow(previous)
        print(json.dumps(previous, allow_nan=False))
        sys.exit(0)
    if sys.argv[1:] == ["--comparison-exits-only"]:
        result = dict(previous)
        advance_short_comparison(result, previous, [], None, {}, exits_only=True)
        print(json.dumps(result, allow_nan=False))
        sys.exit(0)
    if sys.argv[1:]:
        raise SystemExit("unknown arguments")
    from pump_reversal import report as pump_report
    from btc_channel_forward import observe as observe_channel
    channel = observe_channel(previous.get("dailyChannel"), book, allow_entries=False)
    result = report(previous)
    result["dailyChannel"] = channel
    trend = result["marketTrend"]
    end = trend["closedAt"]
    start = previous.get("quarterCoverage", {}).get("since", end)
    entries = trend["entryComparison"]["journal"]
    observed = sum(1 for row in entries if row.get("close", 0) >= start)
    # Journal retention is bounded. Keep lifetime counters beyond the retained rows.
    old = previous.get("quarterCoverage", {})
    if old:
        observed = old["observed"] + int(end > old["last"])
    result["quarterCoverage"] = dict(since=start, last=end, observed=observed,
                                      expected=(end-start)//BAR+1)
    result["pumpReversal"] = pump_report(previous.get("pumpReversal", {}), result["marketTrend"]["closedAt"], allow_entries=False)
    print(json.dumps(result, allow_nan=False))

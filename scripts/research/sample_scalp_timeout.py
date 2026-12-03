"""Observe prospective BTC breakout quotes during an admitted timeout wait."""
import json
import os
import time
from math import isfinite
from pathlib import Path

import publish_btc_scalp as publisher
from btc_scalp_paper import M, QUOTE_OBSERVATION_LIMIT, TARGETED_EXIT, observed_quote, quote_round_trip_comparison, signal
from short_radar import book, read

FORWARD_BAR_LIMIT = 7
FORWARD_QUOTE_LIMIT = 4
QUOTE_WINDOW_MS = 10_000
FORWARD_JOURNAL = "forwardObservationJournal"


def candles(start, end):
    rows = read("market/history-candles", instId="BTC-USDT-SWAP", bar="1m",
                after=end, limit=100)
    if not isinstance(rows, list):
        raise ValueError("invalid candle response")
    bars = {}
    for row in rows:
        try:
            stamp = int(row[0])
            if not start <= stamp < end or row[-1] != "1":
                continue
            opening, high, low, close, volume = map(float,
                (row[1], row[2], row[3], row[4], row[7]))
        except (IndexError, TypeError, ValueError) as error:
            raise ValueError("invalid minute") from error
        if (not all(map(isfinite, (opening, high, low, close, volume)))
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high
                or volume < 0):
            raise ValueError("invalid minute")
        bars[stamp] = opening, high, low, close, volume
    return bars


def _journal(audit):
    journal = audit.get(FORWARD_JOURNAL)
    if not isinstance(journal, dict):
        journal = {}
        audit[FORWARD_JOURNAL] = journal
    journal.setdefault("version", 1)
    journal["requestBudget"] = dict(lookback=1, bars=FORWARD_BAR_LIMIT,
                                    quotes=FORWARD_QUOTE_LIMIT)
    counters = journal.get("counters")
    if not isinstance(counters, dict):
        counters = {}
        journal["counters"] = counters
    for key in ("evaluated", "missed", "rejected", "quota", "overlaps",
                "barRequests", "quoteRequests", "lookbackRequests"):
        if type(counters.get(key)) is not int or counters[key] < 0:
            counters[key] = 0
    for key in ("observations", "gaps"):
        if not isinstance(journal.get(key), list):
            journal[key] = []
    return journal


def _gap(entry_close, bar_close, reason):
    return dict(entrySignalClose=entry_close, barClose=bar_close, reason=reason)


def _valid_quote(quote, bar_close, decision_at=None):
    if not isinstance(quote, dict):
        return False
    at, observed_at = quote.get("at"), quote.get("observedAt")
    bid, ask = quote.get("bid"), quote.get("ask")
    return (
        type(at) is int and bar_close < at
        and type(observed_at) is int and at <= observed_at <= bar_close + QUOTE_WINDOW_MS
        and (decision_at is None or decision_at <= observed_at)
        and isinstance(bid, (int, float)) and not isinstance(bid, bool) and isfinite(bid)
        and isinstance(ask, (int, float)) and not isinstance(ask, bool) and isfinite(ask)
        and 0 < bid <= ask
    )


def _observe_wait(entry, target, initial):
    close = entry["signalClose"]
    audit = initial["quoteAudit"]
    journal = _journal(audit)
    existing = {
        (row.get("entrySignalClose"), row.get("barClose"))
        for key in ("observations", "gaps")
        for row in journal[key]
        if isinstance(row, dict)
    }
    result = dict(observations=[], gaps=[], counters=dict(evaluated=0, missed=0,
                   rejected=0, quota=0, overlaps=0, barRequests=0,
                   quoteRequests=0, lookbackRequests=0))

    def record_gap(bar_close, reason):
        key = (close, bar_close)
        if key not in existing:
            result["gaps"].append(_gap(close, bar_close, reason))
            existing.add(key)

    history_start = close - 21 * M
    result["counters"]["lookbackRequests"] = 1
    try:
        history = candles(history_start, close)
        cached = [history[t] for t in range(history_start, close, M)]
        if len(cached) != 21:
            raise ValueError("incomplete lookback")
    except (KeyError, IndexError, ValueError, OSError, RuntimeError):
        for index in range(1, FORWARD_BAR_LIMIT + 1):
            bar_close = close + index * M
            record_gap(bar_close, "lookback_unavailable")
            result["counters"]["missed"] += 1
        return result

    cache_contiguous = True
    quote_requests = 0
    for index in range(1, FORWARD_BAR_LIMIT + 1):
        bar_close = close + index * M
        key = (close, bar_close)
        if key in existing:
            result["counters"]["overlaps"] += 1
        scheduled = bar_close + 750
        now = int(time.time() * 1000)
        if now < scheduled:
            time.sleep((scheduled - now) / 1000)
        now = int(time.time() * 1000)
        if now > bar_close + QUOTE_WINDOW_MS:
            record_gap(bar_close, "bar_window_missed")
            result["counters"]["missed"] += 1
            cache_contiguous = False
            for remaining in range(index + 1, FORWARD_BAR_LIMIT + 1):
                record_gap(close + remaining * M, "lookback_gap")
                result["counters"]["missed"] += 1
            break
        if not cache_contiguous:
            record_gap(bar_close, "lookback_gap")
            result["counters"]["missed"] += 1
            continue
        if result["counters"]["barRequests"] >= FORWARD_BAR_LIMIT:
            record_gap(bar_close, "bar_request_budget")
            result["counters"]["quota"] += 1
            continue
        result["counters"]["barRequests"] += 1
        try:
            rows = candles(bar_close - M, bar_close)
            bar = rows[bar_close - M]
        except (KeyError, IndexError, ValueError, OSError, RuntimeError):
            record_gap(bar_close, "bar_unavailable")
            result["counters"]["missed"] += 1
            cache_contiguous = False
            continue
        cached.append(bar)
        cached = cached[-21:]
        now = int(time.time() * 1000)
        if now > bar_close + QUOTE_WINDOW_MS:
            record_gap(bar_close, "bar_received_late")
            result["counters"]["missed"] += 1
            continue
        side = signal(cached)
        result["counters"]["evaluated"] += 1
        if not side:
            continue
        if key in existing:
            continue
        if quote_requests >= FORWARD_QUOTE_LIMIT:
            record_gap(bar_close, "quote_request_budget")
            result["counters"]["quota"] += 1
            continue
        decision_at = now
        quote_requests += 1
        result["counters"]["quoteRequests"] += 1
        try:
            quote = book("BTC-USDT-SWAP", decision_at)
        except (KeyError, IndexError, ValueError, OSError, RuntimeError):
            record_gap(bar_close, "quote_unavailable")
            result["counters"]["rejected"] += 1
            continue
        if not _valid_quote(quote, bar_close, decision_at):
            record_gap(bar_close, "quote_not_timely_or_valid")
            result["counters"]["rejected"] += 1
            continue
        result["observations"].append(dict(
            entrySignalClose=close, barClose=bar_close, decisionAt=decision_at,
            side=side, at=quote["at"], observedAt=quote["observedAt"],
            bid=quote["bid"], ask=quote["ask"]))
        existing.add(key)
    return result


def _merge_forward_journal(audit, result):
    journal = _journal(audit)
    counters = journal["counters"]
    for key, value in result["counters"].items():
        counters[key] = counters.get(key, 0) + value
    seen = {
        (row.get("entrySignalClose"), row.get("barClose"))
        for key in ("observations", "gaps")
        for row in journal[key]
        if isinstance(row, dict)
    }
    for key in ("observations", "gaps"):
        retained = journal[key]
        for row in result[key]:
            identity = (row["entrySignalClose"], row["barClose"])
            if identity in seen:
                counters["overlaps"] += 1
                continue
            retained.append(row)
            seen.add(identity)
        journal[key] = retained[-QUOTE_OBSERVATION_LIMIT:]


def follow_up(repo, entry, deadline):
    if entry is None:
        return "no new timely breakout"
    initial = json.loads(publisher.OUTPUT.read_bytes())
    audit = initial["quoteAudit"]
    close = entry["signalClose"]
    side = entry["side"]
    observations = audit["observations"]
    if (type(close) is not int or close % M or type(side) is not int or side not in (-1, 1)
            or close < audit["prospectiveStart"] or entry != audit.get("last")
            or observed_quote(observations, close, side) != entry):
        return "entry receipt not admitted"

    target = close + 10*M
    latest = target + QUOTE_WINDOW_MS
    if observed_quote(observations, target, exit_for=close):
        return "timeout already sampled"
    now = int(time.time()*1000)
    if now < entry["observedAt"] or now > latest or latest > deadline:
        return "outside observation or job window"

    forward = _observe_wait(entry, target, initial)
    delay = target + 750 - int(time.time()*1000)
    if delay > 0:
        time.sleep(delay / 1000)
    timeout_quote = None
    timeout_status = None
    if not target < int(time.time()*1000) <= latest:
        timeout_status = "missed timeout window"
    else:
        try:
            # The scheduled timeout book has priority over all forward observations.
            quote = book("BTC-USDT-SWAP", target+1)
        except (KeyError, IndexError, ValueError, OSError, RuntimeError) as error:
            timeout_status = "timeout book unavailable: " + type(error).__name__
        else:
            if _valid_quote(quote, target):
                timeout_quote = quote
            else:
                timeout_status = "no timely post-timeout book"

    # Restore the latest journal before merging, preserving the existing CAS/retry path.
    publisher.restore(repo)
    updated = json.loads(publisher.PRIOR.read_bytes())
    current = updated["quoteAudit"]
    rows = current["observations"]
    if (updated["start"] != initial["start"]
            or current["prospectiveStart"] != audit["prospectiveStart"] or entry not in rows):
        return "entry no longer matches the durable cohort"
    _merge_forward_journal(current, forward)
    if timeout_quote is not None:
        if not observed_quote(rows, target, exit_for=close):
            sample = dict(signalClose=target, timely=True, source=TARGETED_EXIT,
                          forSignalClose=close, **timeout_quote)
            current["observations"] = (rows + [sample])[-QUOTE_OBSERVATION_LIMIT:]
        current["roundTripComparison"] = quote_round_trip_comparison(updated)
    publisher.OUTPUT.write_text(json.dumps(updated, allow_nan=False) + "\n")
    publication = publisher.publish(repo)
    return publication if timeout_status is None else timeout_status + "; " + publication


if __name__ == "__main__":
    receipt = json.loads(Path(os.environ["SCALP_ENTRY_RECEIPT"]).read_bytes())
    print(follow_up(os.environ["GITHUB_REPOSITORY"], receipt, int(os.environ["SCALP_EXIT_DEADLINE_MS"])))

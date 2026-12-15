"""One prospective quote retry on the next observation after a technical paper miss."""
from fractions import Fraction

from okx_eea_spot_depth import Unavailable, display, rehearse

WINDOW_MS = 15 * 60_000
TECHNICAL_MISSES = frozenset({
    "provider_rate_limited", "provider_http_error", "provider_error", "missing_provider_data",
    "market_depth_unavailable", "stale_or_future_book", "missing_bids", "missing_asks",
    "invalid_book_time", "OSError", "TimeoutError", "URLError", "ConnectionError",
    "ConnectionResetError", "RemoteDisconnected", "JSONDecodeError",
})


def update_retry(state, now, fetch, current, observe_exits):
    study = state.setdefault("quoteRetryShadow", dict(
        startedAt=now, scope="independent 100 USDT opportunities; no reinvestment",
        rule="one retry at next runner observation within original 15 minutes; same cost and exit rules",
        signals={}))
    records = study["signals"]
    for event_id, decision in state["decisions"].items():
        if (event_id not in records and decision["status"] == "skipped"
                and decision.get("reason") in TECHNICAL_MISSES
                and decision["detectedAt"] >= study["startedAt"] and decision.get("symbol")):
            records[event_id] = dict(asset=decision["asset"], symbol=decision["symbol"],
                                     detectedAt=decision["detectedAt"], firstCheckedAt=decision["checkedAt"],
                                     firstReason=decision["reason"], queuedAt=now, status="waiting")

    for event_id, row in records.items():
        symbol = row["symbol"]
        if row["status"] == "open":
            # Use exactly the baseline's sampled full-size stop, trail and timeout on
            # this isolated opportunity. Never put this position on the paper account.
            account = dict(cashUSDT="0", positions={symbol:row["position"]}, closed=[])
            observe_exits(account, fetch, current)
            if account["closed"]:
                row["closed"] = account["closed"][0]
                del row["position"]
                row["status"] = "closed"
            continue
        if row["status"] != "waiting" or now <= row["queuedAt"]:
            continue
        before = current()
        deadline = row["detectedAt"] + WINDOW_MS
        if before > deadline:
            row.update(status="expired", resolvedAt=before)
            continue
        positions = state["positions"]
        if (symbol in positions or any(p["asset"] == row["asset"] for p in positions.values())
                or len(positions) >= 5 or Fraction(state["cashUSDT"]) < 100):
            row.update(status="ineligible_at_retry", resolvedAt=before, reason="held_or_portfolio_limit")
            continue
        row["retryAttemptAt"] = before
        try:
            spec, book = fetch(symbol)
            received = current()
            probe = rehearse(symbol, spec, book, received, "100", state["feeBpsPerSide"])
            if probe["bookTimeMs"] <= row["firstCheckedAt"]:
                raise Unavailable("book_not_newer_than_failed_attempt")
            row["retryQuote"] = probe
            if received > deadline:
                raise Unavailable("outside_entry_window")
            cost = 100 - Fraction(probe["unspentQuote"])
            net = Fraction(probe["netSaleQuote"])
            if net < cost * Fraction("0.99"):
                raise Unavailable("round_trip_cost_above_one_percent")
            row["position"] = dict(eventId=event_id, asset=row["asset"], symbol=symbol,
                                   entryAt=probe["bookTimeMs"], costUSDT=display(cost),
                                   sellBase=probe["sellBase"], peakNetUSDT=display(net),
                                   stopNetUSDT=display(cost*Fraction("0.97")), exitQuoteFailures=[],
                                   entryQuote=probe)
            row["status"] = "open"
        except (ValueError, KeyError, OSError, IndexError, TypeError) as exc:
            row.update(status="retry_failed", reason=str(exc) if isinstance(exc, Unavailable)
                       else type(exc).__name__)
        row["retryCheckedAt"] = current()


def retry_report(study):
    """Report execution coverage directly, keeping strategy-performance assessment separate."""
    rows = []
    for event_id, row in study["signals"].items():
        quote = row.get("retryQuote", {})
        trade = row.get("closed", row.get("position", {}))
        rows.append(dict(eventId=event_id, asset=row["asset"], symbol=row["symbol"],
                         detectedAt=row["detectedAt"], firstCheckedAt=row["firstCheckedAt"],
                         firstReason=row["firstReason"], status=row["status"], reason=row.get("reason"),
                         retryAttemptAt=row.get("retryAttemptAt"), retryCheckedAt=row.get("retryCheckedAt"),
                         resolvedAt=row.get("resolvedAt"), retryBookAt=quote.get("bookTimeMs"),
                         sellBase=quote.get("sellBase"), exitAt=trade.get("exitAt"),
                         exitReason=trade.get("reason")))
    return dict(startedAt=study["startedAt"], scope=study["scope"], rule=study["rule"], signals=rows)

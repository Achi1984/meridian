"""Offline comparison of an existing spot hold/exit and confirmed pump-reversal short."""
import json
import math
import sys
from pathlib import Path

from pump_reversal import BAR, DAY, FEE, advance

MAX_EPISODES = 100
MAX_BARS = 500
MAX_QUOTE_AGE_MS = 10_000
SPOT_FEE = 0.001
SPOT_SLIPPAGE_BPS = 5
SHORT_RISK_USDT = 1.0
SHORT_CAP_USDT = 100.0


def _finite_number(value):
    if isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def _finite_positive(value):
    return _finite_number(value) and float(value) > 0


def _valid_clock(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _book(row, decision_at):
    try:
        at, received = row["at"], row["observedAt"]
        if any(isinstance(row[key], bool) for key in ("bid", "ask", "bidQty", "askQty")):
            return None
        bid, ask = float(row["bid"]), float(row["ask"])
        bid_qty, ask_qty = float(row["bidQty"]), float(row["askQty"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if (not _valid_clock(at) or not _valid_clock(received) or
            at < decision_at or received < at or received - at > MAX_QUOTE_AGE_MS or
            not _finite_positive(bid) or not _finite_positive(ask) or bid > ask or
            not _finite_positive(bid_qty) or not _finite_positive(ask_qty)):
        return None
    return dict(at=at, observedAt=received, bid=bid, ask=ask,
                bidQty=bid_qty, askQty=ask_qty)


def _validate_episode(episode):
    if not isinstance(episode, dict) or episode.get("evidenceType") not in ("synthetic", "recorded"):
        raise ValueError("INVALID_EPISODE")
    if not isinstance(episode.get("underlying"), str) or not episode["underlying"]:
        raise ValueError("INVALID_UNDERLYING")
    clocks = ("entryReferenceAt", "decisionAt", "expiresAt", "valuationAt")
    if any(not _valid_clock(episode.get(key)) for key in clocks):
        raise ValueError("INVALID_CLOCKS")
    if not (episode["entryReferenceAt"] < episode["decisionAt"] <=
            episode["expiresAt"] <= episode["valuationAt"]):
        raise ValueError("INVALID_CLOCK_ORDER")
    if episode["expiresAt"] > episode["entryReferenceAt"] + DAY:
        raise ValueError("EXPIRY_EXCEEDS_REVERSAL_WINDOW")
    if not _finite_positive(episode.get("breakoutLevel")):
        raise ValueError("INVALID_BREAKOUT_LEVEL")
    spot = episode.get("spot")
    if (not isinstance(spot, dict) or spot.get("underlying") != episode["underlying"] or
            not _finite_positive(spot.get("entryPrice")) or
            not _finite_number(spot.get("quantity")) or float(spot["quantity"]) < 0):
        raise ValueError("INVALID_SPOT_POSITION")
    if (not _finite_positive(episode.get("valuationPrice")) or
            episode.get("valuationPriceAt") != episode["valuationAt"]):
        raise ValueError("INVALID_VALUATION_PRICE")
    bars = episode.get("candles")
    if not isinstance(bars, list) or not 21 <= len(bars) <= MAX_BARS:
        raise ValueError("INVALID_CANDLE_COUNT")
    previous_close = None
    for row in bars:
        if not isinstance(row, dict) or not _valid_clock(row.get("closeAt")):
            raise ValueError("INVALID_CANDLE")
        try:
            if any(isinstance(row[key], bool) for key in ("open", "high", "low", "close", "volume")):
                raise ValueError
            values = [float(row[key]) for key in ("open", "high", "low", "close", "volume")]
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError("INVALID_CANDLE") from None
        o, high, low, close, volume = values
        if (not all(math.isfinite(value) for value in values) or
                not (0 < low <= min(o, close) <= max(o, close) <= high) or volume < 0):
            raise ValueError("INVALID_CANDLE")
        if previous_close is not None and row["closeAt"] - previous_close != BAR:
            raise ValueError("CANDLE_GAP")
        previous_close = row["closeAt"]
    if bars[0]["closeAt"] != episode["entryReferenceAt"] + BAR:
        raise ValueError("INVALID_FIRST_CANDLE_TIME")
    if episode["decisionAt"] not in {row["closeAt"] for row in bars}:
        raise ValueError("DECISION_CANDLE_MISSING")
    spot_books, perp_books = episode.get("spotBooks", []), episode.get("perpBooks", [])
    if (not isinstance(spot_books, list) or not isinstance(perp_books, list) or
            len(spot_books) > MAX_BARS * 2 or len(perp_books) > MAX_BARS * 2):
        raise ValueError("INVALID_BOOKS")
    if any(not isinstance(row, dict) or not _valid_clock(row.get("at"))
           for row in spot_books + perp_books):
        raise ValueError("INVALID_BOOK_TIMESTAMP")


def _spot_arms(episode):
    spot = episode["spot"]
    quantity = float(spot["quantity"])
    entry = float(spot["entryPrice"])
    mark = float(episode["valuationPrice"])
    basis = quantity * entry
    hold_value = quantity * mark
    hold = dict(status="VALUED", quantity=quantity, entryReferenceAt=episode["entryReferenceAt"],
                valuationAt=episode["valuationAt"], markPrice=mark, value=hold_value,
                grossPnlUSDT=hold_value - basis, netPnlUSDT=hold_value - basis,
                fees=0.0, slippage=0.0)
    if quantity <= 0:
        return hold, dict(status="NOT_APPLICABLE_NO_INVENTORY", soldQuantity=0.0,
                          fee=0.0, slippage=0.0, value=None,
                          grossPnlUSDT=None, netPnlUSDT=None)
    bars = episode["candles"]
    index = next(i for i, row in enumerate(bars) if row["closeAt"] == episode["decisionAt"])
    candle = bars[index]
    level = episode["breakoutLevel"]
    if index == 0:
        return hold, dict(status="UNKNOWN_PRIOR_CLOSE", soldQuantity=None, value=None,
                          fee=None, slippage=None, grossPnlUSDT=None, netPnlUSDT=None)
    if not (float(bars[index - 1]["close"]) >= float(level) > float(candle["close"])):
        return hold, dict(status="NOT_TRIGGERED", soldQuantity=0.0, fee=0.0,
                          slippage=0.0, value=hold_value,
                          grossPnlUSDT=hold_value - basis, netPnlUSDT=hold_value - basis)
    quote = _quote(episode, "spotBooks", episode["decisionAt"], episode["expiresAt"])
    if quote is None:
        return hold, dict(status="UNKNOWN_EXECUTION_EVIDENCE", soldQuantity=None,
                          fee=None, slippage=None, value=None,
                          grossPnlUSDT=None, netPnlUSDT=None)
    sold = quantity / 2
    if quote["bidQty"] < sold:
        return hold, dict(status="UNKNOWN_INSUFFICIENT_DEPTH", soldQuantity=None,
                          fee=None, slippage=None, value=None,
                          grossPnlUSDT=None, netPnlUSDT=None)
    decision_close = float(candle["close"])
    if quote["bid"] < decision_close * 0.95:
        return hold, dict(status="UNKNOWN_ADVERSE_GAP", soldQuantity=None,
                          fee=None, slippage=None, value=None,
                          grossPnlUSDT=None, netPnlUSDT=None)
    fill = quote["bid"] * (1 - SPOT_SLIPPAGE_BPS / 10_000)
    proceeds = sold * fill
    fee = proceeds * SPOT_FEE
    slippage = sold * (quote["bid"] - fill)
    gross_value = sold * fill + (quantity - sold) * mark
    value = gross_value - fee
    return hold, dict(status="EXECUTED", decisionAt=episode["decisionAt"],
                      bookAt=quote["at"], fillAt=quote["observedAt"],
                      soldQuantity=sold, bid=quote["bid"],
                      fillPrice=fill, fee=fee, slippage=slippage, value=value,
                      grossPnlUSDT=gross_value - basis, netPnlUSDT=value - basis,
                      slippageIncludedInGross=True,
                      valuationAt=episode["valuationAt"],
                      remainingQuantity=quantity - sold,
                      differenceVsHold=value - hold_value)


def _valid_contract(contract, underlying):
    return (isinstance(contract, dict) and contract.get("verified") is True and
            contract.get("region") == "OKX" and
            contract.get("instType") == "SWAP" and contract.get("state") == "live" and
            contract.get("ctType") == "linear" and contract.get("settleCcy") == "USDT" and
            contract.get("quoteCcy") == "USDT" and contract.get("ctValCcy") == underlying and
            contract.get("instId") == f"{underlying}-USDT-SWAP" and
            _finite_positive(contract.get("ctVal")) and _finite_positive(contract.get("minSz")) and
            _finite_positive(contract.get("lotSz")) and _finite_positive(contract.get("tickSz")))


def _quote(episode, key, close_at, deadline):
    # Books use base-asset quantities (OKX contract sizes converted at ingestion).
    symbol = episode["underlying"] + ("-USDT-SWAP" if key == "perpBooks" else "-USDT")
    candidates = []
    for row in episode.get(key, []):
        if not isinstance(row, dict) or row.get("instId") != symbol or row.get("region") != "OKX":
            continue
        quote = _book(row, close_at)
        if quote and quote["observedAt"] <= min(deadline, close_at + MAX_QUOTE_AGE_MS):
            candidates.append(quote)
    return min(candidates, key=lambda item: (item["observedAt"], item["at"]), default=None)


def _short_arm(episode):
    contract = episode.get("contract")
    underlying = episode.get("underlying")
    if not _valid_contract(contract, underlying):
        return dict(status="UNAVAILABLE_UNVERIFIED_CONTRACT", provisional=True)
    event = dict(start=episode["entryReferenceAt"], cursor=episode["entryReferenceAt"] + 4 * BAR)
    bars = []
    leg = None
    arm = None
    for index, row in enumerate(episode["candles"]):
        close_at = row["closeAt"]
        if close_at > episode["valuationAt"]:
            break
        bars.append(tuple(float(row[key]) for key in ("open", "high", "low", "close", "volume")))
        if index < 4:
            continue
        if leg:
            quote = _quote(episode, "perpBooks", close_at, episode["valuationAt"])
            if quote:
                ask = quote["ask"]
                reason = ("stop" if ask >= stop else "target" if ask <= leg["target"] else
                          "timeout" if quote["observedAt"] >= leg["entryAt"] + 16 * BAR else None)
                if reason:
                    if quote["askQty"] < qty:
                        return dict(status="UNKNOWN_INSUFFICIENT_EXIT_DEPTH",
                                    setup=arm, exitReason=reason, provisional=True)
                    leg.update(status="closed", exitAt=quote["observedAt"],
                               exitBook=quote, reason=reason)
                    break
            continue
        if close_at > episode["expiresAt"]:
            break
        # The existing forward state machine emits confirmed setups even without an execution quote.
        prior = set(event)
        failed_high = (event.get("twoCloseSetup") or {}).get("stop")
        advance(event, bars, close_at, None)
        if close_at < episode["decisionAt"]:
            continue
        arm = next((name for name in ("twoCloses", "retest")
                    if name not in prior and event.get(name, {}).get("status") == "noQuote"), None)
        if not arm:
            continue
        quote = _quote(episode, "perpBooks", close_at, episode["expiresAt"])
        if not quote:
            return dict(status="UNKNOWN_EXECUTION_EVIDENCE", setup=arm, provisional=True)
        failed_peak = float(failed_high if arm == "twoCloses" else max(event["stop"], bars[-1][1]))
        stop = failed_peak + float(contract["tickSz"])
        entry = quote["bid"]
        if abs(entry / bars[-1][3] - 1) > 0.05:
            return dict(status="UNKNOWN_ADVERSE_GAP", setup=arm, provisional=True)
        if entry >= stop or quote["ask"] >= stop:
            return dict(status="INVALIDATED_BEFORE_ENTRY", setup=arm, provisional=False)
        contract_value = float(contract["ctVal"])
        lot = float(contract["lotSz"])
        raw_qty = min(SHORT_CAP_USDT / entry, SHORT_RISK_USDT / (stop - entry + FEE * (entry + stop)))
        contract_qty = math.floor(raw_qty / contract_value / lot) * lot
        qty = contract_qty * contract_value
        if contract_qty < float(contract["minSz"]):
            return dict(status="UNKNOWN_UNEXECUTABLE_SIZE", setup=arm, provisional=True)
        if qty > quote["bidQty"]:
            return dict(status="UNKNOWN_INSUFFICIENT_DEPTH", setup=arm, provisional=True)
        leg = dict(status="open", entryAt=quote["observedAt"], entryBook=quote,
                   failedHigh=failed_peak, stop=stop, qty=qty,
                   target=max(0, entry - 2 * (stop - entry)))
    if not leg:
        if episode["candles"][-1]["closeAt"] + BAR <= episode["expiresAt"]:
            return dict(status="UNKNOWN_INCOMPLETE_CANDLES", provisional=True)
        return dict(status="NO_CONFIRMED_SETUP", provisional=False, directArmIgnored=("direct" in event))
    funding = episode.get("funding")
    closed = leg.get("status") == "closed"
    funding_end = leg.get("exitAt", episode["valuationAt"])
    coverage = episode.get("fundingCoverage", {})
    funding_complete = (isinstance(coverage, dict) and coverage.get("complete") is True and
                        _valid_clock(coverage.get("fromAt")) and
                        _valid_clock(coverage.get("throughAt")) and
                        coverage["fromAt"] <= leg["entryAt"] and
                        coverage["throughAt"] >= funding_end and isinstance(funding, list) and
                        all(isinstance(row, dict) and _valid_clock(row.get("at")) and
                            coverage["fromAt"] <= row["at"] <= coverage["throughAt"] and
                            _finite_positive(row.get("mark")) and
                            _finite_number(row.get("rate"))
                            for row in funding) and len({row["at"] for row in funding}) == len(funding))
    funding_usdt = None
    if funding_complete:
        funding_usdt = sum(qty * float(row["mark"]) * float(row["rate"])
                           for row in funding
                           if leg["entryAt"] < row["at"] <= funding_end)
    exit_book = leg.get("exitBook", {})
    if closed:
        exit_price = float(exit_book["ask"])
        entry_mid = (float(leg["entryBook"]["bid"]) + float(leg["entryBook"]["ask"])) / 2
        exit_mid = (float(exit_book["bid"]) + exit_price) / 2
        gross = qty * (entry_mid - exit_mid)
        fees = qty * (entry + exit_price) * FEE
        slippage = qty * ((entry_mid - entry) + (exit_price - exit_mid))
        net_before_funding = gross - fees - slippage
        exit_evidence = "EXECUTABLE"
        expected_net = qty * (entry - exit_price - FEE * (entry + exit_price))
        if not math.isclose(net_before_funding, expected_net, rel_tol=1e-12, abs_tol=1e-12):
            return dict(status="UNKNOWN_ACCOUNTING_MISMATCH", setup=arm, provisional=True)
    else:
        exit_price = None
        entry_mid = (entry + leg["entryBook"]["ask"]) / 2
        gross = qty * (entry_mid - float(episode["valuationPrice"]))
        fees = qty * entry * FEE
        slippage = qty * ((float(leg["entryBook"]["bid"]) + float(leg["entryBook"]["ask"])) / 2 - entry)
        net_before_funding = None
        mark_usdt = gross - fees - slippage + (funding_usdt or 0)
        exit_evidence = "UNAVAILABLE_OR_NOT_EXECUTED"
    return dict(status="CLOSED" if closed else "OPEN_MARKED_PROVISIONAL",
                setup=arm, entryAt=leg["entryAt"], entryBid=entry,
                entryBookAt=leg["entryBook"]["at"],
                contractQty=contract_qty, qty=qty,
                notionalUSDT=qty * entry, riskAtStopUSDT=qty * (stop - entry + FEE * (entry + stop)),
                riskCapUSDT=SHORT_RISK_USDT, notionalCapUSDT=SHORT_CAP_USDT,
                stop=stop, failedHigh=leg["failedHigh"],
                timeoutAt=leg["entryAt"] + 16 * BAR,
                target=leg["target"], exitAt=leg.get("exitAt"),
                exitAsk=exit_price, exitBookAt=exit_book.get("at"),
                exitReason=leg.get("reason"), exitEvidence=exit_evidence,
                grossUSDT=gross, feesUSDT=fees,
                slippageUSDT=slippage, netBeforeFundingUSDT=net_before_funding,
                fundingUSDT=funding_usdt, fundingComplete=funding_complete,
                fundingConvention="positive_rate_credits_short",
                netUSDT=(net_before_funding + funding_usdt
                         if closed and funding_usdt is not None else None),
                markUSDT=(mark_usdt if not closed else None),
                markIncludesExitCosts=False,
                provisional=not (closed and funding_complete),
                valuationAt=episode["valuationAt"])


def compare_episode(episode):
    _validate_episode(episode)
    hold, partial = _spot_arms(episode)
    return dict(schemaVersion="PUMP_EXIT_SHORT_COMPARISON_V1",
                evidenceType=episode["evidenceType"], episodeId=episode.get("id"),
                clocks={key: episode[key] for key in
                        ("entryReferenceAt", "decisionAt", "expiresAt", "valuationAt")},
                commonValuationPrice=float(episode["valuationPrice"]),
                arms=dict(hold=hold, partialSpotExit=partial, confirmedShort=_short_arm(episode)),
                ordersPlaced=False, borrowing=False, accountIntegration=False)


def _synthetic_episode(name, *, rally=False, retest=False, inventory=1.0,
                       spot_book=True, depth=10.0, valid_contract=True,
                       missing_side=None):
    start = 1_800_000_000_000
    bars = [dict(closeAt=start + (index + 1) * BAR, open=98, high=100, low=96,
                 close=99, volume=200) for index in range(20)]
    if rally:
        bars.extend([
            dict(closeAt=start + 21 * BAR, open=100, high=110, low=99, close=109, volume=800),
            dict(closeAt=start + 22 * BAR, open=109, high=115, low=108, close=114, volume=900),
        ])
    else:
        bars.extend([
            dict(closeAt=start + 21 * BAR, open=101, high=102, low=97, close=99, volume=500),
            dict(closeAt=start + 22 * BAR, open=98, high=99, low=94, close=95, volume=500),
            dict(closeAt=start + 23 * BAR, open=100 if retest else 96,
                 high=104 if retest else 97, low=94, close=95, volume=500),
            dict(closeAt=start + 24 * BAR, open=96, high=97, low=94, close=95, volume=500),
        ])
    while bars[-1]["closeAt"] < start + 40 * BAR:
        next_close = bars[-1]["closeAt"] + BAR
        previous = bars[-1]["close"]
        bars.append(dict(closeAt=next_close, open=previous, high=previous + 0.2,
                         low=previous - 0.2, close=previous, volume=200))
    decision = start + 22 * BAR
    perp = [dict(instId="ALT-USDT-SWAP", region="OKX", at=row["closeAt"],
                 observedAt=row["closeAt"] + 100, bid=94.8, ask=94.9,
                 bidQty=depth, askQty=depth) for row in bars]
    spot = ([dict(instId="ALT-USDT", region="OKX", at=decision,
                  observedAt=decision + 100, bid=94.8, ask=94.9,
                  bidQty=depth, askQty=depth)] if spot_book else [])
    if missing_side:
        if spot:
            spot[0].pop(missing_side)
        next(row for row in perp if row["at"] == start + 23 * BAR).pop(missing_side)
    contract = dict(region="OKX", instType="SWAP", state="live", ctType="linear",
                    settleCcy="USDT", quoteCcy="USDT", ctValCcy="ALT",
                    instId="ALT-USDT-SWAP", ctVal=1, minSz=0.01, lotSz=0.01, tickSz=0.01,
                    verified=True)
    if not valid_contract:
        contract = None
    return dict(id=name, evidenceType="synthetic", underlying="ALT", entryReferenceAt=start,
                decisionAt=decision, expiresAt=start + 40 * BAR,
                valuationAt=start + 40 * BAR, valuationPriceAt=start + 40 * BAR,
                breakoutLevel=96, valuationPrice=bars[-1]["close"],
                spot=dict(underlying="ALT", entryPrice=100, quantity=inventory),
                candles=bars, spotBooks=spot, perpBooks=perp, contract=contract, funding=[])


def synthetic_episodes():
    return [
        _synthetic_episode("continued-rally", rally=True),
        _synthetic_episode("genuine-failed-breakout"),
        _synthetic_episode("failed-retest", retest=True),
        _synthetic_episode("empty-spot-position", inventory=0),
        _synthetic_episode("missing-spot-book", spot_book=False),
        _synthetic_episode("missing-bid-side", missing_side="bid"),
        _synthetic_episode("missing-ask-side", missing_side="ask"),
        _synthetic_episode("insufficient-perp-size", depth=0.00001),
        _synthetic_episode("missing-perp-contract", valid_contract=False),
    ]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--synthetic"]:
        episodes = synthetic_episodes()
    elif len(argv) == 1:
        path = Path(argv[0])
        if path.stat().st_size > 5_000_000:
            raise ValueError("INPUT_BYTE_LIMIT")
        episodes = json.loads(path.read_text(encoding="utf-8"))
    else:
        raise ValueError("USAGE: pump_exit_short_comparison.py --synthetic | <episodes.json>")
    if not isinstance(episodes, list) or not 1 <= len(episodes) <= MAX_EPISODES:
        raise ValueError("INVALID_EPISODE_COUNT")
    print(json.dumps([compare_episode(episode) for episode in episodes],
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

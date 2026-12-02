"""Offline comparison of an existing spot hold/exit and confirmed pump-reversal short."""
import json
import math
import sys
from pathlib import Path

from pump_reversal import BAR, FEE, advance

MAX_EPISODES = 100
MAX_BARS = 500
MAX_QUOTE_AGE_MS = 10_000
SPOT_FEE = 0.001
SPOT_SLIPPAGE_BPS = 5
SHORT_RISK_USDT = 1.0
SHORT_CAP_USDT = 100.0


def _finite_positive(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def _valid_clock(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _book(row, decision_at, *, require_both=True):
    try:
        at, received = row["at"], row["observedAt"]
        bid, ask = float(row["bid"]), float(row["ask"])
        bid_qty, ask_qty = float(row["bidQty"]), float(row["askQty"])
    except (KeyError, TypeError, ValueError):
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
    clocks = ("entryReferenceAt", "decisionAt", "expiresAt", "valuationAt")
    if any(not _valid_clock(episode.get(key)) for key in clocks):
        raise ValueError("INVALID_CLOCKS")
    if not (episode["entryReferenceAt"] < episode["decisionAt"] <=
            episode["expiresAt"] <= episode["valuationAt"]):
        raise ValueError("INVALID_CLOCK_ORDER")
    if not _finite_positive(episode.get("breakoutLevel")):
        raise ValueError("INVALID_BREAKOUT_LEVEL")
    spot = episode.get("spot")
    if (not isinstance(spot, dict) or not _finite_positive(spot.get("entryPrice")) or
            not isinstance(spot.get("quantity"), (int, float)) or
            not math.isfinite(spot["quantity"]) or spot["quantity"] < 0):
        raise ValueError("INVALID_SPOT_POSITION")
    if not _finite_positive(episode.get("valuationPrice")):
        raise ValueError("INVALID_VALUATION_PRICE")
    bars = episode.get("candles")
    if not isinstance(bars, list) or not 21 <= len(bars) <= MAX_BARS:
        raise ValueError("INVALID_CANDLE_COUNT")
    previous_close = None
    for row in bars:
        if not isinstance(row, dict) or not _valid_clock(row.get("closeAt")):
            raise ValueError("INVALID_CANDLE")
        try:
            values = [float(row[key]) for key in ("open", "high", "low", "close", "volume")]
        except (KeyError, TypeError, ValueError):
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
    if not isinstance(episode.get("spotBooks", []), list) or not isinstance(episode.get("perpBooks", []), list):
        raise ValueError("INVALID_BOOKS")


def _decision_candle(episode):
    matches = [row for row in episode["candles"] if row["closeAt"] == episode["decisionAt"]]
    return matches[-1] if matches else None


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
                          fee=0.0, slippage=0.0, value=None, pnlBeforeCosts=None)
    candle = _decision_candle(episode)
    if candle is None or candle["close"] >= episode["breakoutLevel"]:
        return hold, dict(status="NOT_TRIGGERED", soldQuantity=0.0, fee=0.0,
                          slippage=0.0, value=hold_value,
                          grossPnlUSDT=hold_value - basis, netPnlUSDT=hold_value - basis)
    books = sorted((row for row in episode.get("spotBooks", [])
                    if isinstance(row, dict) and row.get("at", -1) >= episode["decisionAt"]),
                   key=lambda row: row.get("at", -1))
    quote = _book(books[0], episode["decisionAt"]) if books else None
    if quote is None or quote["observedAt"] - episode["decisionAt"] > MAX_QUOTE_AGE_MS:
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
    gross_value = sold * quote["bid"] + (quantity - sold) * mark
    value = gross_value - fee - slippage
    return hold, dict(status="EXECUTED", decisionAt=episode["decisionAt"],
                      fillAt=quote["observedAt"], soldQuantity=sold, bid=quote["bid"],
                      fillPrice=fill, fee=fee, slippage=slippage, value=value,
                      grossPnlUSDT=gross_value - basis, netPnlUSDT=value - basis,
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
            _finite_positive(contract.get("lotSz")))


def _short_arm(episode):
    contract = episode.get("contract")
    underlying = episode.get("underlying")
    if not _valid_contract(contract, underlying):
        return dict(status="UNAVAILABLE_UNVERIFIED_CONTRACT", provisional=True)
    books = {row.get("at"): row for row in episode.get("perpBooks", [])
             if isinstance(row, dict)}
    event = dict(start=episode["entryReferenceAt"],
                 cursor=episode["entryReferenceAt"] + 4 * BAR)
    bars = []
    eligible = None
    for index, row in enumerate(episode["candles"]):
        close_at = row["closeAt"]
        bars.append(tuple(float(row[key]) for key in ("open", "high", "low", "close", "volume")))
        if index < 4:
            continue
        quote_row = books.get(close_at)
        quote = _book(quote_row, close_at) if quote_row else None
        if quote is not None and quote["observedAt"] - close_at > MAX_QUOTE_AGE_MS:
            quote = None
        if quote is not None:
            quote["bidQty"] = float(quote["bidQty"])
            quote["askQty"] = float(quote["askQty"])
        advance(event, bars, close_at, quote)
        if close_at >= episode["expiresAt"]:
            break
        for arm in ("twoCloses", "retest"):
            leg = event.get(arm, {})
            if eligible is None and leg.get("status") == "open":
                eligible = (arm, leg)
            if eligible is None and leg.get("status") in ("insufficientDepth", "noQuote"):
                return dict(status=("UNKNOWN_INSUFFICIENT_DEPTH" if
                                    leg["status"] == "insufficientDepth" else
                                    "UNKNOWN_EXECUTION_EVIDENCE"),
                            setup=arm, provisional=True)
            if eligible is None and leg.get("status") == "invalidated":
                return dict(status="INVALIDATED_BEFORE_ENTRY", setup=arm, provisional=False)
            if eligible is None and leg.get("status") == "open":
                eligible = (arm, leg)
            if eligible and leg.get("status") == "closed":
                break
        if eligible and eligible[1].get("status") == "closed":
            break
    if not eligible:
        return dict(status="NO_CONFIRMED_SETUP", provisional=False,
                    directArmIgnored=("direct" in event))
    arm, leg = eligible
    stop = float(leg["stop"])
    entry = float(leg["entry"])
    entry_bar = next((row for row in episode["candles"]
                      if row["closeAt"] == leg.get("entryBook", {}).get("at")), None)
    if (entry_bar is None or entry > float(entry_bar["close"]) * 1.05):
        return dict(status="UNKNOWN_ADVERSE_GAP", setup=arm, provisional=True)
    contract = episode["contract"]
    contract_value = float(contract["ctVal"])
    raw_contracts = min(SHORT_CAP_USDT / (entry * contract_value),
                        SHORT_RISK_USDT /
                        (stop - entry + FEE * (entry + stop)) / contract_value)
    lot = float(contract["lotSz"])
    contract_qty = math.floor(raw_contracts / lot) * lot
    qty = contract_qty * contract_value
    if stop <= entry or contract_qty < float(contract["minSz"]) or qty > float(leg["qty"]) + 1e-12:
        return dict(status="UNKNOWN_UNEXECUTABLE_SIZE", setup=arm, provisional=True)
    if qty * entry > SHORT_CAP_USDT + 1e-9:
        return dict(status="UNKNOWN_RISK_CAP", setup=arm, provisional=True)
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
                            leg["entryAt"] < row["at"] <= funding_end and
                            _finite_positive(row.get("mark")) and
                            isinstance(row.get("rate"), (int, float)) and math.isfinite(row["rate"])
                            for row in funding))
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
    else:
        exit_price = None
        gross = qty * (entry - float(episode["valuationPrice"]))
        fees = qty * entry * FEE
        slippage = qty * ((float(leg["entryBook"]["bid"]) + float(leg["entryBook"]["ask"])) / 2 - entry)
        net_before_funding = None
        exit_evidence = "UNAVAILABLE_OR_NOT_EXECUTED"
    return dict(status="CLOSED" if closed else "OPEN_MARKED_PROVISIONAL",
                setup=arm, entryAt=leg["entryAt"], entryBid=entry,
                contractQty=contract_qty, qty=qty,
                notionalUSDT=qty * entry, riskAtStopUSDT=qty * (stop - entry + FEE * (entry + stop)),
                riskCapUSDT=SHORT_RISK_USDT, notionalCapUSDT=SHORT_CAP_USDT,
                stop=stop, timeoutAt=leg["entryAt"] + 16 * BAR,
                target=leg["target"], exitAt=leg.get("exitAt"),
                exitAsk=exit_price, exitEvidence=exit_evidence,
                grossUSDT=gross, feesUSDT=fees,
                slippageUSDT=slippage, netBeforeFundingUSDT=net_before_funding,
                fundingUSDT=funding_usdt, fundingComplete=funding_complete,
                netUSDT=(net_before_funding + funding_usdt
                         if closed and funding_usdt is not None else None),
                markUSDT=(net_before_funding if not closed else None),
                provisional=not (closed and funding_complete),
                valuationAt=episode["valuationAt"])


def compare_episode(episode):
    _validate_episode(episode)
    hold, partial = _spot_arms(episode)
    return dict(schemaVersion="PUMP_EXIT_SHORT_COMPARISON_V1",
                evidenceType=episode["evidenceType"], episodeId=episode.get("id"),
                clocks={key: episode[key] for key in
                        ("entryReferenceAt", "decisionAt", "expiresAt", "valuationAt")},
                commonValuationPrice=episode["valuationPrice"],
                arms=dict(hold=hold, partialSpotExit=partial, confirmedShort=_short_arm(episode)),
                ordersPlaced=False, borrowing=False, accountIntegration=False)


def _synthetic_episode(name, *, rally=False, inventory=1.0, spot_book=True, depth=10.0,
                       valid_contract=True):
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
            dict(closeAt=start + 23 * BAR, open=96, high=97, low=94, close=95, volume=500),
            dict(closeAt=start + 24 * BAR, open=96, high=97, low=94, close=95, volume=500),
        ])
    while bars[-1]["closeAt"] < start + 40 * BAR:
        next_close = bars[-1]["closeAt"] + BAR
        previous = bars[-1]["close"]
        bars.append(dict(closeAt=next_close, open=previous, high=previous + 0.2,
                         low=previous - 0.2, close=previous, volume=200))
    decision = start + (22 if rally else 22) * BAR
    perp = [dict(at=row["closeAt"], observedAt=row["closeAt"] + 100,
                 bid=94.8, ask=94.9, bidQty=depth, askQty=depth) for row in bars]
    spot = ([dict(at=decision, observedAt=decision + 100, bid=94.8, ask=94.9,
                  bidQty=depth, askQty=depth)] if spot_book else [])
    contract = dict(region="OKX", instType="SWAP", state="live", ctType="linear",
                    settleCcy="USDT", quoteCcy="USDT", ctValCcy="ALT",
                    instId="ALT-USDT-SWAP", ctVal=1, minSz=0.01, lotSz=0.01,
                    verified=True)
    if not valid_contract:
        contract = None
    return dict(id=name, evidenceType="synthetic", underlying="ALT", entryReferenceAt=start,
                decisionAt=decision, expiresAt=start + 40 * BAR,
                valuationAt=start + 40 * BAR, breakoutLevel=96,
                valuationPrice=90, spot=dict(entryPrice=100, quantity=inventory),
                candles=bars, spotBooks=spot, perpBooks=perp, contract=contract, funding=[])


def synthetic_episodes():
    return [
        _synthetic_episode("continued-rally", rally=True),
        _synthetic_episode("genuine-failed-breakout"),
        _synthetic_episode("empty-spot-position", inventory=0),
        _synthetic_episode("missing-spot-book", spot_book=False),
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
    print(json.dumps([compare_episode(episode) for episode in episodes], indent=2))


if __name__ == "__main__":
    main()

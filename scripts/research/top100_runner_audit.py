"""Signal-to-book diagnostics. Null fields mean the journal has no comparable evidence."""
from fractions import Fraction


def reference_close(series, instrument, detected):
    """Last completed five-minute interval, same market in the pinned scanner snapshot."""
    if not series or (series.get("exchange"), series.get("symbol"), series.get("quote")) != (
            "okx", instrument, "USDT"):
        return None
    duration = 300_000
    end = detected - detected % duration
    for bar in reversed(series.get("bars", [])):
        if bar[0] == end-duration and bar[2] > 0:
            return dict(at=end, closeUSDT=str(bar[2]), basis="preceding_5m_close")
    return None


def build_report(state):
    trades = {p["eventId"]: p for p in [*state["closed"], *state["positions"].values()]}
    rows = []
    for identity, decision in sorted(state["decisions"].items(), key=lambda item: item[1]["detectedAt"]):
        pos = trades.get(identity, {})
        probe = pos.get("entryQuote", {})
        quote = decision.get("firstExecutableQuote", {})
        at = quote.get("at", probe.get("bookTimeMs"))
        cost = quote.get("costUSDT", pos.get("costUSDT"))
        bought = quote.get("grossBuyBase", probe.get("buyBase"))
        ref = decision.get("referenceClose")
        vwap = Fraction(cost)/Fraction(bought) if cost and bought else None
        change = float(100*(vwap/Fraction(ref["closeUSDT"])-1)) if ref and vwap else None
        exit_quote = pos.get("lastExitQuote")
        rows.append(dict(eventId=identity, **decision, symbolOrMarket=pos.get("symbol") or decision.get("symbol"),
                         executableAt=at, delayMs=at-decision["detectedAt"] if at is not None else None,
                         reference=ref, askVwapUSDT=float(vwap) if vwap else None,
                         changeFromReferencePct=change, fullSizeBuyBase=bought,
                         fullSizeSellBase=quote.get("sellBase", probe.get("sellBase")),
                         entryFeeBase=quote.get("buyFeeBase", probe.get("buyFeeBase")),
                         sameBookSellFeeUSDT=quote.get("sellFeeUSDT", probe.get("sellFeeQuote")),
                         initialRoundTripNetUSDT=quote.get("netSaleUSDT", probe.get("netSaleQuote")),
                         lastExitQuote=exit_quote, stopNetUSDT=pos.get("stopNetUSDT"),
                         exitQuoteFailures=pos.get("exitQuoteFailures"), lastFailedExit=pos.get("lastExitAttempt"),
                         exitAt=pos.get("exitAt"), exitReason=pos.get("reason"),
                         stopShortfallUSDT=(float(Fraction(pos["stopNetUSDT"]) -
                                                  Fraction(exit_quote["netUSDT"]))
                                            if pos.get("reason") == "stop" and exit_quote else None),
                         realizedExitFeeUSDT=(float(Fraction(exit_quote["grossUSDT"]) -
                                                    Fraction(exit_quote["netUSDT"]))
                                              if pos.get("exitAt") and exit_quote and
                                              exit_quote.get("grossUSDT") else None),
                         netRealizedUSDT=pos.get("netPnlUSDT")))
    return dict(asOf=state["asOf"], sourceRevision=state["sourceRevision"],
                modeledFeeBpsPerSide=state["feeBpsPerSide"], signals=rows,
                timingShadow=state["timingShadow"])

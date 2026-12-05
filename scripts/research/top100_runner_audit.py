"""Signal-to-book diagnostics. Null fields mean the journal has no comparable evidence."""
from collections import Counter
from fractions import Fraction

from top100_runner_equity import valuation

# Exact CoinGecko asset IDs. A USD trading pair or a price near one is insufficient.
USD_STABLECOINS = frozenset({
    "tether", "usd-coin", "usds", "dai", "ripple-usd", "global-dollar", "usd1-wlfi",
    "paypal-usd", "first-digital-usd", "true-usd", "ethena-usde",
})
FLOATING_ASSETS = frozenset({"algorand", "bitcoin", "ethereum", "solana", "ripple",
                             "cardano", "dogecoin", "avalanche-2", "chainlink"})


def asset_class(asset):
    if asset in USD_STABLECOINS:
        return "usdStablecoin"
    if asset in FLOATING_ASSETS:
        return "floatingAsset"
    return "unclassified"


def signal_mix(rows, positions):
    summary = {}
    for category in ("usdStablecoin", "floatingAsset", "unclassified"):
        group = [r for r in rows if r["assetClass"] == category]
        skips = Counter(r.get("reason", "unknown") for r in group if r["status"] == "skipped")
        summary[category] = dict(signals=len(group),
                                 paperEntries=sum(r["status"] == "paper_entry" for r in group),
                                 skippedByReason=dict(skips),
                                 openPositions=sum(asset_class(p["asset"]) == category for p in positions))
    return summary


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
        rows.append(dict(eventId=identity, **decision, assetClass=asset_class(decision["asset"]), symbolOrMarket=pos.get("symbol") or decision.get("symbol"),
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
                classificationVersion=1, signalMix=signal_mix(rows, state["positions"].values()),
                portfolio=valuation(state), timingShadow=state["timingShadow"])

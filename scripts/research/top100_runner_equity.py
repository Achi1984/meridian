"""Paper liquidation value from sampled full-size exit proceeds, net of modeled fees."""
from fractions import Fraction

from okx_eea_spot_depth import display


def signed(value):
    return ("-" if value < 0 else "") + display(abs(value))


def valuation(state):
    cash = Fraction(state["cashUSDT"])
    realized = sum((Fraction(p["netPnlUSDT"]) for p in state["closed"]), Fraction(0))
    open_net = Fraction(0)
    open_cost = Fraction(0)
    marks = {}
    for symbol, position in state["positions"].items():
        quote = position.get("lastExitQuote") or {}
        entry = position.get("entryQuote") or {}
        at = quote.get("at") if quote else entry.get("bookTimeMs")
        net = quote.get("netUSDT") if quote else entry.get("netSaleQuote")
        failure = position.get("lastExitAttempt") or {}
        age = state["asOf"] - at if type(at) is int else None
        reason = None
        if age is None or net is None or position.get("costUSDT") is None:
            reason = "missing_full_size_valuation"
        elif quote.get("fullSizeBase") is not None and (position.get("sellBase") is None or
                Fraction(quote["fullSizeBase"]) != Fraction(position["sellBase"])):
            reason = "quantity_mismatch"
        elif failure.get("at", -1) >= at:
            reason = "later_exit_attempt_failed"
        elif not 0 <= age <= 60_000:
            reason = "stale_or_future_valuation"
        source = ("full_size_exit" if quote.get("fullSizeBase") is not None else
                  "legacy_full_position_exit" if quote else "entry_round_trip")
        marks[symbol] = dict(source=source, quoteAt=at, ageMs=age, reason=reason,
                             netUSDT=net if reason is None else None)
        if reason is None:
            open_net += Fraction(net)
            open_cost += Fraction(position["costUSDT"])
    complete = all(row["reason"] is None for row in marks.values())
    return dict(cashUSDT=signed(cash), realizedUSDT=signed(realized), marks=marks,
                maxQuoteAgeMs=60_000, complete=complete,
                unrealizedUSDT=signed(open_net-open_cost) if complete else None,
                liquidationEquityUSDT=signed(cash+open_net) if complete else None)

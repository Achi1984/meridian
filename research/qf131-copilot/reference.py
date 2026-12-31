"""Independent synthetic shared-portfolio exit reference; not an execution model."""

from decimal import Decimal, InvalidOperation

MINUTE = 60_000
SPECS = {
    "ALGO-120": ("ALGO", Decimal(10), Decimal("0.0007")),
    "ALGO-240": ("ALGO", Decimal(10), Decimal("0.0007")),
    "WLD": ("WLD", Decimal(1), Decimal("0.0008")),
}


def _number(value, *, zero=False):
    if isinstance(value, bool):
        raise ValueError("invalid number")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("invalid number") from None
    if not result.is_finite() or result < 0 or (not zero and result == 0):
        raise ValueError("invalid number")
    return result


def _time(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid timestamp")
    return value


def _quote(books, asset, side, contracts, unit, fee, at, mode, until):
    deadline = (at // MINUTE + 1) * MINUTE - 1 if mode == "strict" else at + MINUTE
    if until <= deadline:
        return {"status": "pending"}
    candidates = []
    try:
        for book in books:
            if book["asset"] != asset:
                continue
            request = _time(book["request"])
            if at < request <= deadline:
                candidates.append(book)
    except (KeyError, TypeError, ValueError):
        return {"status": "invalid_book"}
    if not candidates:
        return {"status": "no_book"}
    request = min(book["request"] for book in candidates)
    first = [book for book in candidates if book["request"] == request]
    if any(book != first[0] for book in first[1:]):
        return {"status": "ambiguous_book"}
    book = first[0]
    try:
        asof, received = _time(book["asof"]), _time(book["received"])
        if not (at < asof <= received and request <= received <= deadline):
            raise ValueError("invalid clocks")
        sides = {}
        for key in ("bids", "asks"):
            levels = book[key]
            if len(levels) != 20:
                raise ValueError("incomplete book")
            parsed = []
            for price, size in levels:
                price, size = _number(price), _number(size)
                if size != size.to_integral_value():
                    raise ValueError("fractional contracts")
                if parsed and (price >= parsed[-1][0] if key == "bids" else price <= parsed[-1][0]):
                    raise ValueError("unordered book")
                parsed.append((price, int(size)))
            sides[key] = parsed
        if sides["bids"][0][0] >= sides["asks"][0][0]:
            raise ValueError("crossed book")
        remaining, gross = contracts, Decimal(0)
        for price, size in sides["bids" if side == 1 else "asks"]:
            amount = min(remaining, size)
            gross += amount * unit * price
            remaining -= amount
            if not remaining:
                break
        if remaining:
            return {"status": "insufficient_depth", "request": request, "asof": asof}
        return {"status": "quoted", "request": request, "asof": asof,
                "received": received, "net": side * gross - gross * fee}
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return {"status": "invalid_book", "request": request}


def portfolio(positions, warnings, books, window_start, window_end, until, warnings_complete):
    """Evaluate pre-reserved synthetic positions; timestamps are UTC milliseconds.

    Position IDs must already be reconciled to their warnings. No account or
    reservation state is derived, mutated, or released by this function.
    """
    _time(window_start)
    _time(window_end)
    _time(until)
    if window_start >= window_end or type(warnings_complete) is not bool:
        raise ValueError("invalid observation window")
    positions, warnings, books = list(positions), list(warnings), list(books)
    by_id = {}
    for p in positions:
        identity = p["id"]
        if not isinstance(identity, str) or not identity or identity in by_id:
            raise ValueError("invalid position identity")
        if p["arm"] not in SPECS or type(p["side"]) is not int or p["side"] not in (-1, 1):
            raise ValueError("invalid instrument or side")
        if p["arm"] != "WLD" and p["side"] != 1:
            raise ValueError("invalid ALGO side")
        start = _time(p["start"])
        journal = p["journal"]
        if journal is not None and _time(journal) <= start:
            raise ValueError("invalid journal time")
        asset, unit, fee = SPECS[p["arm"]]
        contracts = int(_number(p["nominal"], zero=True) // (_number(p["entry"]) * unit))
        by_id[identity] = (p, asset, unit, fee, contracts)

    selected = {}
    for warning in warnings:
        identity = warning["position"]
        if identity not in by_id or type(warning["provisional"]) is not bool:
            raise ValueError("unreconciled warning")
        at = _time(warning["at"])
        p = by_id[identity][0]
        if (warning["provisional"] and window_start <= at < min(window_end, until)
                and p["start"] <= at and (p["journal"] is None or at < p["journal"])):
            if identity not in selected or at < selected[identity]:
                selected[identity] = at

    results = {}
    for identity, (p, asset, unit, fee, contracts) in by_id.items():
        early = selected.get(identity)
        record = results[identity] = {
            "warning": early, "contracts": contracts, "comparisons": {},
            "status": "selected" if early is not None else "no_warning",
        }
        if early is None:
            continue
        targets = {"journal": p["journal"]}
        targets.update({f"{m}m": early + m * MINUTE for m in (15, 30, 60)})
        for label, late in targets.items():
            record["comparisons"][label] = {}
            for mode in ("strict", "diagnostic"):
                result = record["comparisons"][label][mode] = {
                    "status": "pending", "net_delta": None,
                }
                if not contracts:
                    result["status"] = "no_reserved_lot"
                elif late is not None and late > early and late < until:
                    a = _quote(books, asset, p["side"], contracts, unit, fee, early, mode, until)
                    b = _quote(books, asset, p["side"], contracts, unit, fee, late, mode, until)
                    result.update(early=a, late=b)
                    if a["status"] == b["status"] == "quoted":
                        if a["request"] == b["request"] or a["asof"] == b["asof"]:
                            result["status"] = "same_book"
                        elif a["received"] >= late:
                            result["status"] = "not_early"
                        else:
                            result.update(status="paired", net_delta=a["net"] - b["net"])
                    else:
                        result["status"] = "unavailable"

    summaries = {}
    for label in ("journal", "15m", "30m", "60m"):
        summaries[label] = {}
        for mode in ("strict", "diagnostic"):
            rows = [(identity, results[identity]["comparisons"][label][mode])
                    for identity in selected]
            used = {}
            for identity, row in rows:
                asset = by_id[identity][1]
                for leg in ("early", "late"):
                    quote = row.get(leg, {})
                    if quote.get("status") != "quoted":
                        continue
                    for key in ("request", "asof"):
                        used.setdefault((asset, key, quote[key]), set()).add(identity)
            shared = set().union(*(ids for ids in used.values() if len(ids) > 1))
            for identity, row in rows:
                if identity in shared and row["status"] == "paired":
                    row.update(status="shared_book", net_delta=None)
            paired = sum(row["status"] == "paired" for _, row in rows)
            complete = warnings_complete and until >= window_end
            total = (sum((row["net_delta"] for _, row in rows), Decimal(0))
                     if rows and complete and paired == len(rows) else None)
            summaries[label][mode] = {
                "selected": len(rows), "paired": paired,
                "unavailable": len(rows) - paired, "coverage_complete": complete,
                "net_delta": total,
            }
    return {"positions": results, "summaries": summaries}

"""Prospective public OKX book observations, separate from the frozen carry replay."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, localcontext
import json
import math
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import btc_funding_carry as carry

# First decision after deployment of the public-book observer. Frozen in UTC.
FIRST_EXPECTED_SLOT = 1_796_173_200_000  # 2026-12-02 01:00 UTC
MIN_SETUP_MS = 120_000

SPOT, SWAP = "BTC-USDT", "BTC-USDT-SWAP"
CONFIG = {
    "version": 1, "periodMs": carry.PERIOD, "offsetMs": carry.HOUR,
    "windowMs": 60_000, "freshnessMs": 5_000, "skewMs": 2_000,
    "spot": SPOT, "swap": SWAP, "swapBtcPerContract": "0.01",
}


def new_journal(now, start=FIRST_EXPECTED_SLOT):
    return {"config": CONFIG.copy(), "createdAt": now, "start": start, "armedAt": None, "slots": []}


def validate(journal):
    if journal.get("config") != CONFIG or type(journal.get("createdAt")) is not int:
        raise ValueError("observer configuration changed")
    start = journal.get("start")
    if (type(start) is not int or (start <= journal["createdAt"] and start != FIRST_EXPECTED_SLOT)
            or start < carry.START + carry.HOUR or (start - carry.HOUR) % carry.PERIOD):
        raise ValueError("invalid observer start")
    slots = journal.get("slots")
    if not isinstance(slots, list):
        raise ValueError("invalid observer slots")
    armed = journal.get("armedAt")
    if (armed is not None and (type(armed) is not int or armed < journal["createdAt"])) or (slots and armed is None):
        raise ValueError("invalid observer arming time")
    for i, record in enumerate(slots):
        if record.get("slot") != start + i * carry.PERIOD or record["slot"] > carry.END + carry.HOUR:
            raise ValueError("invalid observer slot sequence")


def public_read(path, **params):
    url = "https://www.okx.com/api/v5/" + path + "?" + urlencode(params)
    with urlopen(Request(url, headers={"User-Agent": "Meridian-carry-book-paper/1"}), timeout=5) as response:
        payload = json.load(response)
    if payload.get("code") != "0" or not isinstance(payload.get("data"), list):
        raise ValueError("invalid public response")
    return payload["data"]


def public_book(symbol):
    rows = public_read("market/books", instId=symbol, sz=1)
    if len(rows) != 1:
        raise ValueError("invalid public book response")
    return rows[0]


def read_pair(read=public_book, clock=lambda: int(time.time() * 1000), metadata_read=public_read):
    def one(symbol):
        try:
            raw = read(symbol)
            return {"instrument": symbol, "observedAt": clock(), "raw": raw}
        except Exception as exc:
            return {"instrument": symbol, "observedAt": clock(), "error": str(exc)}
    def metadata():
        try:
            carry.check_okx_sizes(metadata_read)
            return {"valid": True, "checkedAt": clock()}
        except Exception as exc:
            return {"valid": False, "checkedAt": clock(), "error": str(exc)}
    with ThreadPoolExecutor(max_workers=3) as pool:
        spot = pool.submit(one, SPOT)
        swap = pool.submit(one, SWAP)
        spec = pool.submit(metadata)
        return spot.result(), swap.result(), spec.result()


def normalize(book, slot):
    if "error" in book:
        raise ValueError("missing book")
    raw, observed = book["raw"], book["observedAt"]
    stamp = int(raw["ts"])
    if not (slot <= observed <= slot + CONFIG["windowMs"]
            and slot <= stamp <= observed and observed - stamp <= CONFIG["freshnessMs"]):
        raise ValueError("stale or untimely book")
    out = {"instrument": book["instrument"], "observedAt": observed, "exchangeAt": stamp,
           "freshnessMs": observed - stamp}
    factor = Decimal(CONFIG["swapBtcPerContract"]) if book["instrument"] == SWAP else Decimal(1)
    for side in ("bids", "asks"):
        price, quantity = map(Decimal, raw[side][0][:2])
        if not price.is_finite() or not quantity.is_finite() or price <= 0 or quantity <= 0:
            raise ValueError("invalid book level")
        price_float, btc_float, venue_float = float(price), float(quantity * factor), float(quantity)
        if not all(math.isfinite(value) and value > 0 for value in (price_float, btc_float, venue_float)):
            raise ValueError("unrepresentable book level")
        out[side] = {"price": price_float, "quantityBtc": btc_float, "venueQuantity": venue_float}
    if out["bids"]["price"] >= out["asks"]["price"]:
        raise ValueError("crossed book")
    return out


def capture(slot, pair):
    record = {"slot": slot, "status": "unresolved", "books": list(pair[:2]), "metadata": pair[2]}
    try:
        if not pair[2]["valid"]:
            raise ValueError("instrument specification unavailable or changed")
        spot, swap = [normalize(book, slot) for book in pair[:2]]
        if spot["instrument"] != SPOT or swap["instrument"] != SWAP:
            raise ValueError("instrument mismatch")
        if (abs(spot["exchangeAt"] - swap["exchangeAt"]) > CONFIG["skewMs"]
                or abs(spot["observedAt"] - swap["observedAt"]) > CONFIG["skewMs"]):
            raise ValueError("asynchronous pair")
        record.update(status="eligible", spot=spot, swap=swap,
                      exchangeSkewMs=abs(spot["exchangeAt"] - swap["exchangeAt"]),
                      receiptSkewMs=abs(spot["observedAt"] - swap["observedAt"]))
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError, OverflowError) as exc:
        record["reason"] = str(exc)
    return record


def advance(journal, now, fetch_pair=read_pair):
    validate(journal)
    if journal["armedAt"] is None:
        raise ValueError("observer must be armed after initial publication")
    slot = journal["start"] + len(journal["slots"]) * carry.PERIOD
    while slot <= min(now, carry.END + carry.HOUR):
        if slot <= journal["armedAt"]:
            journal["slots"].append({"slot": slot, "status": "missed", "reason": "cohort not armed before slot"})
        elif slot - journal["createdAt"] < MIN_SETUP_MS:
            journal["slots"].append({"slot": slot, "status": "missed", "reason": "insufficient setup time before slot"})
        elif now > slot + CONFIG["windowMs"]:
            journal["slots"].append({"slot": slot, "status": "missed", "reason": "observation window elapsed"})
        else:
            journal["slots"].append(capture(slot, fetch_pair()))
        slot += carry.PERIOD
    return journal


def references(now, read):
    """Reconstruct exact filtered replay transitions, only after hourly opens confirm."""
    carry.check_okx_sizes(read)
    last = min(carry.END, ((now - 2 * carry.HOUR) // carry.PERIOD) * carry.PERIOD)
    if last < carry.START:
        return {}
    first = carry.START - 20 * carry.PERIOD
    rates = carry.history(read, "public/funding-rate-history", SWAP, first, last, True)
    if set(rates) != set(range(first, last + 1, carry.PERIOD)):
        raise ValueError("incomplete funding history")
    marks = carry.history(read, "market/history-mark-price-candles", SWAP, carry.START, last)
    spot = carry.history(read, "market/history-candles", SPOT, carry.START + carry.HOUR, last + carry.HOUR)
    swap = carry.history(read, "market/history-candles", SWAP, carry.START + carry.HOUR, last + carry.HOUR)
    warmup = [rates[t] for t in range(first, carry.START, carry.PERIOD)]
    events, result, previous_qty = [], {}, 0
    for t in range(carry.START, last + 1, carry.PERIOD):
        events.append((t, rates[t], marks[t], spot[t + carry.HOUR], swap[t + carry.HOUR]))
        account = carry.replay(events, carry.START, warmup=warmup, step=carry.OKX_BTC_STEP)
        qty = account["quantity"]
        action = "entry" if not previous_qty and qty else "exit" if previous_qty and not qty else "idle"
        result[t + carry.HOUR] = {"slot": t + carry.HOUR, "action": action,
                                   "quantityBtc": qty if action == "entry" else previous_qty if action == "exit" else 0,
                                   "spotInstrument": SPOT, "swapInstrument": SWAP,
                                   "spotOpen": spot[t + carry.HOUR], "swapOpen": swap[t + carry.HOUR]}
        previous_qty = qty
    return result


def validate_reference(slot, reference):
    if (slot != reference.get("slot") or reference.get("spotInstrument") != SPOT
            or reference.get("swapInstrument") != SWAP):
        raise ValueError("reference mismatch")
    action = reference["action"]
    qty = reference["quantityBtc"]
    if (action not in ("entry", "exit", "idle") or not isinstance(qty, (int, float))
            or not math.isfinite(qty) or qty < 0
            or (action == "idle") != (qty == 0)
            or Decimal(str(qty)) % carry.OKX_BTC_STEP != 0
            or any(not isinstance(reference.get(key), (int, float))
                   or not math.isfinite(reference[key]) or reference[key] <= 0
                   for key in ("spotOpen", "swapOpen"))):
        raise ValueError("invalid reference")


def compare(record, reference):
    validate_reference(record["slot"], reference)
    if (record["status"] != "eligible" or record["spot"]["instrument"] != SPOT
            or record["swap"]["instrument"] != SWAP):
        raise ValueError("book mismatch")
    action = reference["action"]
    if action == "idle":
        return {"action": "idle"}
    qty = reference["quantityBtc"]
    spot_side, swap_side = ("asks", "bids") if action == "entry" else ("bids", "asks")
    spot, swap = record["spot"][spot_side], record["swap"][swap_side]
    spot_depth = Decimal(str(record["books"][0]["raw"][spot_side][0][1]))
    contracts = Decimal(str(record["books"][1]["raw"][swap_side][0][1]))
    with localcontext() as context:
        context.prec = max(context.prec, len(contracts.as_tuple().digits))
        swap_depth = contracts * Decimal(CONFIG["swapBtcPerContract"])
    quantity = Decimal(str(qty))
    joint_depth = min(quantity, spot_depth, swap_depth)
    covered = (joint_depth // carry.OKX_BTC_STEP) * carry.OKX_BTC_STEP
    unresolved = quantity - covered
    # Positive differences are adverse to the modeled long-spot/short-swap basket.
    direction = 1 if action == "entry" else -1
    spot_diff = direction * (spot["price"] - reference["spotOpen"])
    swap_diff = -direction * (swap["price"] - reference["swapOpen"])
    return {"action": action, "quantityBtc": qty, "coveredBtc": float(covered),
            "unresolvedBtc": float(unresolved),
            "spotDepthBtc": spot["quantityBtc"], "swapDepthBtc": swap["quantityBtc"],
            "spotDepthBtcExact": format(spot_depth, "f"), "swapDepthBtcExact": format(swap_depth, "f"),
            "fullCoverage": unresolved == 0, "spotSide": spot_side, "swapSide": swap_side,
            "spotDifferencePerBtc": spot_diff, "swapDifferencePerBtc": swap_diff,
            "pairDifferencePerBtc": spot_diff + swap_diff,
            "coveredPairDifferenceUsdt": float(covered) * (spot_diff + swap_diff) if covered else None,
            "reference": reference}


def report(journal, refs):
    validate(journal)
    rows = []
    counts = dict(expectedDecisions=len(journal["slots"]), validPairs=0, eligibleActions=0,
                  matchedActions=0, unresolvedDecisions=0, unresolvedReferences=0,
                  unresolvedQuotes=0, idleDecisions=0, partialCoverage=0,
                  zeroUsableDepth=0, missedSlots=0)
    for record in journal["slots"]:
        row = {"slot": record["slot"], "observation": record["status"]}
        if record["status"] == "eligible":
            counts["validPairs"] += 1
        else:
            counts["unresolvedQuotes"] += 1
        if record["status"] == "missed":
            counts["missedSlots"] += 1
        ref = refs.get(record["slot"])
        if ref:
            try:
                validate_reference(record["slot"], ref)
            except (ValueError, KeyError, TypeError, ArithmeticError):
                ref = None
        if not ref:
            counts["unresolvedReferences"] += 1
        if ref and ref.get("action") in ("entry", "exit"):
            counts["eligibleActions"] += 1
        if ref and ref.get("action") == "idle":
            counts["idleDecisions"] += 1
            row["action"] = "idle"
            if record["status"] != "eligible":
                counts["unresolvedDecisions"] += 1
        elif record["status"] == "eligible" and ref:
            try:
                row["comparison"] = compare(record, ref)
                comparison = row["comparison"]
                if comparison["fullCoverage"]:
                    counts["matchedActions"] += 1
                else:
                    counts["unresolvedDecisions"] += 1
                    if comparison["coveredBtc"]:
                        counts["partialCoverage"] += 1
                    else:
                        counts["zeroUsableDepth"] += 1
            except (ValueError, KeyError, TypeError, IndexError, ArithmeticError):
                counts["unresolvedDecisions"] += 1
        else:
            counts["unresolvedDecisions"] += 1
        rows.append(row)
    return {"label": "Prospective public OKX paper top-of-book observation — not fills or PnL",
            "config": journal["config"], "createdAt": journal["createdAt"], "armedAt": journal["armedAt"],
            "start": journal["start"], "counts": counts, "slots": rows}

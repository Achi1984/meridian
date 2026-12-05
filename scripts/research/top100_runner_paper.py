"""Forward-only 1,000 USDT Top-100 breakout paper account using public OKX spot depth."""
import gzip
import json
import re
import sys
import time
from datetime import datetime
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from okx_eea_spot_depth import Unavailable, consume, display, levels, number, public_row, rehearse

MINUTE = 60_000
DAY = 1440 * MINUTE
FEE_BPS = "20"
FEE = Fraction(FEE_BPS) / 10000


def clock():
    return time.time_ns() // 1_000_000


def stamp(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


def books(symbol):
    spec = public_row("public/instruments", dict(instType="SPOT", instId=symbol))
    book = public_row("market/books", dict(instId=symbol, sz=50))
    return spec, book


def advance(state, events, now, fetch=books, current=clock):
    positions = state["positions"]
    cash = Fraction(state["cashUSDT"])
    for symbol, pos in list(positions.items()):
        try:
            spec, book = fetch(symbol)
            at = int(book["ts"])
            if not (pos["entryAt"] < at and 0 <= current() - at <= 5000):
                raise Unavailable("stale_or_future_book")
            if (spec["instId"], spec["instType"], spec["state"]) != (symbol, "SPOT", "live"):
                raise Unavailable("instrument_unavailable")
            qty = number(pos["sellBase"])
            lot = number(spec["lotSz"])
            if qty % lot or qty < number(spec["minSz"]):
                raise Unavailable("unexecutable_quantity")
            bids = levels(book["bids"], "bids", number(spec["tickSz"]), lot)
            asks = levels(book["asks"], "asks", number(spec["tickSz"]), lot)
            if bids[0][0] >= asks[0][0]:
                raise Unavailable("locked_or_crossed_book")
            if at <= pos.get("lastExitQuote", {}).get("at", pos["entryAt"]):
                raise Unavailable("nonadvancing_book")
            proceeds = consume(bids, qty) * (1 - FEE)
            pos["lastExitQuote"] = dict(at=at, netUSDT=display(proceeds))
            peak = max(Fraction(pos["peakNetUSDT"]), proceeds)
            pos["peakNetUSDT"] = display(peak)
            cost = Fraction(pos["costUSDT"])
            floor = cost * Fraction("0.97")
            if peak >= cost * Fraction("1.10"):
                floor = max(cost, peak * Fraction("0.92"))
            pos["stopNetUSDT"] = display(floor)
            reason = "stop" if proceeds <= floor else "timeout" if at-pos["entryAt"] >= DAY else None
            if reason:
                cash += proceeds
                state["closed"].append(dict(**pos, exitAt=at, reason=reason,
                                            netPnlUSDT=(("-" if proceeds < cost else "") +
                                                        display(abs(proceeds-cost)))))
                del positions[symbol]
        except (ValueError, KeyError, OSError, IndexError, TypeError) as exc:
            pos["lastExitAttempt"] = dict(at=current(), reason=str(exc) if isinstance(exc, Unavailable)
                                          else type(exc).__name__)

    for event in sorted(events, key=lambda e: (e["detectedAt"], e["eventId"])):
        detected = stamp(event["detectedAt"])
        if (event["type"] != "breakout" or not 1 <= event["rank"] <= 100 or
                detected < state["startedAt"] or not 0 <= now-detected <= 15*MINUTE or
                event["eventId"] in state["decisions"]):
            continue
        decision = dict(asset=event["id"], detectedAt=detected, rank=event["rank"])
        state["decisions"][event["eventId"]] = decision
        market = event.get("market") or {}
        symbol = market.get("symbol", "")
        try:
            if (event.get("marketStatus") != "verified" or market.get("exchange") != "okx" or
                    market.get("quote") != "USDT" or symbol != str(market.get("base"))+"-USDT" or
                    not re.fullmatch(r"[A-Z0-9]{1,24}-USDT", symbol)):
                raise Unavailable("unverified_okx_usdt_market")
            if symbol in positions or any(p["asset"] == event["id"] for p in positions.values()):
                raise Unavailable("already_held")
            if len(positions) >= 5 or cash < 100:
                raise Unavailable("portfolio_limit")
            spec, book = fetch(symbol)
            received = current()
            probe = rehearse(symbol, spec, book, received, "100", FEE_BPS)
            if not detected <= probe["bookTimeMs"] <= detected + 15*MINUTE or received-detected > 15*MINUTE:
                raise Unavailable("outside_entry_window")
            cost = 100 - Fraction(probe["unspentQuote"])
            net = Fraction(probe["netSaleQuote"])
            if net < cost * Fraction("0.99"):
                raise Unavailable("round_trip_cost_above_one_percent")
            positions[symbol] = dict(asset=event["id"], symbol=symbol, eventId=event["eventId"],
                                     entryAt=probe["bookTimeMs"], costUSDT=display(cost),
                                     sellBase=probe["sellBase"], peakNetUSDT=display(net),
                                     stopNetUSDT=display(cost*Fraction("0.97")), entryQuote=probe)
            cash -= cost
            decision["status"] = "paper_entry"
        except (ValueError, KeyError, OSError, IndexError, TypeError) as exc:
            decision.update(status="skipped", reason=str(exc) if isinstance(exc, Unavailable)
                            else type(exc).__name__)
        decision["checkedAt"] = current()
    state.update(cashUSDT=display(cash), asOf=current())


def main(folder, revision):
    path = folder / "top100-runner-paper.json"
    now = clock()
    state = json.loads(path.read_bytes()) if path.exists() else dict(
        startedAt=now, cashUSDT="1000", positions={}, closed=[], decisions={}, feeBpsPerSide=FEE_BPS)
    manifest = json.loads(gzip.decompress((folder/"spot-discovery-state.json.gz").read_bytes()))
    events = []
    for name in manifest["archives"]:
        match = re.fullmatch(r"spot-discovery-events-([a-f0-9]{64})\.json\.gz", name)
        if not match:
            raise ValueError("invalid signal archive name")
        data = (folder/name).read_bytes()
        if sha256(data).hexdigest() != match[1]:
            raise ValueError("signal archive hash mismatch")
        events.extend(json.loads(gzip.decompress(data)))
    advance(state, events, now)
    state["sourceRevision"] = revision
    path.write_text(json.dumps(state, allow_nan=False, sort_keys=True)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])

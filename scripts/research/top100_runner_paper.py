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

import top100_runner_fee_maker as passive
from top100_runner_breadth import update as update_breadth
from top100_runner_capacity import track as track_capacity
from top100_runner_coverage import update_coverage
from top100_runner_early import update as update_early
from top100_runner_matched import reconcile
from top100_runner_retry import retry_report, update_retry
from top100_runner_shadow import update_shadow
from top100_runner_audit import asset_class, reference_close, build_report
from okx_eea_spot_depth import Unavailable, consume, display, levels, number, public_row, rehearse

MINUTE = 60_000
DAY = 1440 * MINUTE
FEE_BPS = "20"
FEE = Fraction(FEE_BPS) / 10000


BREADTH_KEYS = {"breadth-original": "original", "breadth-no-usd-pegs": "noUsdPegs"}


def clock():
    return time.time_ns() // 1_000_000


def stamp(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


def books(symbol):
    spec = public_row("public/instruments", dict(instType="SPOT", instId=symbol))
    book = public_row("market/books", dict(instId=symbol, sz=50))
    return spec, book


def observe_exits(state, fetch, current, fee=FEE):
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
            previous_at = pos.get("lastExitQuote", {}).get("at", pos["entryAt"])
            proceeds = consume(bids, qty) * (1 - fee)
            pos["lastExitQuote"] = dict(at=at, netUSDT=display(proceeds),
                                        previousFullSizeAt=previous_at, bid=display(bids[0][0]), ask=display(asks[0][0]),
                                        fullSizeBase=display(qty),
                                        grossUSDT=display(proceeds / (1-fee)))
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
            pos.setdefault("exitQuoteFailures", []).append(pos["lastExitAttempt"])

    state["cashUSDT"] = display(cash)


def advance(state, events, now, fetch=books, current=clock, series=None, *, cost_limit_bps=None, chronological=False, taker_bps=FEE_BPS, maker=False):
    update_shadow(state, now)
    before = len(state["closed"])
    observe_exits(state, fetch, current, Fraction(taker_bps)/10000)
    # A cached purchase must not spend cash or capacity released by a later book.
    if chronological:
        for trade in state["closed"][before:]:
            state["lastFillMs"] = max(state.get("lastFillMs", 0), trade["exitAt"])
    pending = {}
    if maker:
        pending = state.setdefault("pending", {})
        passive.settle(state, now, fetch, current)
    positions = state["positions"]
    cash = Fraction(state["cashUSDT"])
    for event in sorted(events, key=lambda e: (e["detectedAt"], e["eventId"])):
        detected = stamp(event["detectedAt"])
        if (event["type"] != "breakout" or not 1 <= event["rank"] <= 100 or
                detected < state["startedAt"] or now < detected or
                event["eventId"] in state["decisions"]):
            continue
        decision = dict(asset=event["id"], detectedAt=detected, rank=event["rank"])
        state["decisions"][event["eventId"]] = decision
        market = event.get("market") or {}
        symbol = market.get("symbol", "")
        decision["symbol"] = symbol or None
        decision["referenceClose"] = reference_close((series or {}).get(event["id"]), symbol, detected)
        try:
            if now-detected > 15*MINUTE:
                raise Unavailable("expired_before_check")
            if (event.get("marketStatus") != "verified" or market.get("exchange") != "okx" or
                    market.get("quote") != "USDT" or symbol != str(market.get("base"))+"-USDT" or
                    not re.fullmatch(r"[A-Z0-9]{1,24}-USDT", symbol)):
                raise Unavailable("unverified_okx_usdt_market")
            if symbol in pending or any(p["asset"] == event["id"] for p in pending.values()):
                raise Unavailable("limit_pending")
            if symbol in positions or any(p["asset"] == event["id"] for p in positions.values()):
                raise Unavailable("already_held")
            if maker and (len(positions)+len(pending) >= 5 or cash < 100*(1+len(pending))):
                raise Unavailable("portfolio_limit")
            if len(positions) >= 5 or cash < 100:
                decision["capacityAtSkip"] = dict(slotsFull=len(positions) >= 5, cashBelowBudget=cash < 100,
                    cashUSDT=display(cash), openPositions=len(positions),
                    stablecoinPositions=sum(asset_class(p["asset"]) == "usdStablecoin"
                                            for p in positions.values()))
                raise Unavailable("portfolio_limit")
            decision["entryProbeStarted"] = True
            spec, book = fetch(symbol)
            decision["entryBookReturned"] = True
            received = current()
            probe = rehearse(symbol, spec, book, received, "100", taker_bps)
            if probe["bookTimeMs"] < detected:
                raise Unavailable("outside_entry_window")
            if chronological and probe["bookTimeMs"] < state.get("lastFillMs", 0):
                raise Unavailable("book_before_last_fill")
            cost = 100 - Fraction(probe["unspentQuote"])
            net = Fraction(probe["netSaleQuote"])
            decision["firstExecutableQuote"] = dict(at=probe["bookTimeMs"],
                grossBuyBase=probe["buyBase"], sellBase=probe["sellBase"],
                costUSDT=display(cost), netSaleUSDT=probe["netSaleQuote"],
                bid=book["bids"][0][0], ask=book["asks"][0][0],
                buyFeeBase=probe["buyFeeBase"], sellFeeUSDT=probe["sellFeeQuote"])
            if received-detected > 15*MINUTE:
                raise Unavailable("outside_entry_window")
            if maker:
                passive.place(state, decision, event, symbol, spec, book, received, cost_limit_bps)
                continue
            if net < cost * Fraction("0.99"):
                raise Unavailable("round_trip_cost_above_one_percent")
            if cost_limit_bps is not None and (cost-net)*10000 > cost*cost_limit_bps:
                raise Unavailable("round_trip_cost_above_study_limit")
            positions[symbol] = dict(asset=event["id"], symbol=symbol, eventId=event["eventId"],
                                     entryAt=probe["bookTimeMs"], costUSDT=display(cost), exitQuoteFailures=[],
                                     sellBase=probe["sellBase"], peakNetUSDT=display(net),
                                     stopNetUSDT=display(cost*Fraction("0.97")), entryQuote=probe)
            if chronological:
                state["lastFillMs"] = probe["bookTimeMs"]
            cash -= cost
            decision["status"] = "paper_entry"
        except (ValueError, KeyError, OSError, IndexError, TypeError) as exc:
            decision.update(status="skipped", reason=str(exc) if isinstance(exc, Unavailable)
                            else type(exc).__name__)
        decision["checkedAt"] = current()
    state.update(cashUSDT=display(cash), asOf=current())


def write_stable_ab(folder, events, series, revision):
    from top100_runner_stable_ab import update

    checkpoint = folder / "top100-runner-stable-ab-state.json"
    report_path = folder / "top100-runner-stable-ab.json"
    if checkpoint.exists() != report_path.exists():
        raise ValueError("Incomplete Top-100 stablecoin comparison checkpoint/report pair")
    state = {}
    if checkpoint.exists():
        state = json.loads(checkpoint.read_bytes())
        previous_report = json.loads(report_path.read_bytes())
        if not state.get("sourceRevision") or previous_report.get("sourceRevision") != state["sourceRevision"]:
            raise ValueError("Top-100 stablecoin report and checkpoint disagree")
    report = update(state, events, clock(), books, clock, advance, series)
    state["sourceRevision"] = revision
    report["sourceRevision"] = revision
    checkpoint.write_text(json.dumps(state, allow_nan=False, sort_keys=True) + "\n")
    report_path.write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")


def parked(folder, retired, key):
    """A retired or paused ledger is read-only. Its receipt file also locks it."""
    return key in retired or (folder / f"top100-runner-{key}-retired.json").exists()


def main(folder, revision, *, skip_stable=False, allow_early=False, retired=frozenset()):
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
    # A retired Runner ledger is neither advanced nor rewritten: no booking, no simulated sale.
    frozen = parked(folder, retired, "paper")
    if not frozen:
        advance(state, events, now, series=manifest["state"]["observations"]["series"])
        update_shadow(state, state["asOf"])
        update_retry(state, now, books, clock, observe_exits)
    discovery = json.loads((folder/"spot-discovery.json").read_bytes())
    # Coverage only feeds the Early diagnostic. For a frozen ledger use a scratch copy.
    coverage = update_coverage(dict(runnerCoverage=state.get("runnerCoverage", {"recentCompleted": []}))
                               if frozen else state, manifest["state"], events, now, revision, discovery)
    # Frozen ledgers remain available at the original paths for historical readers.
    if allow_early and not (folder / "top100-runner-early-retired.json").exists():
        early_path = folder / "top100-runner-early-state.json"
        early = json.loads(early_path.read_bytes()) if early_path.exists() else {}
        early_report = update_early(early, manifest["state"], discovery, events, revision,
                                    clock(), clock, books, advance, coverage)
        early_report["matchedEpisodes"] = reconcile(early_report, early["account"], state)
        (folder/"top100-runner-early.json").write_text(json.dumps(early_report, allow_nan=False)+"\n")
        early_path.write_text(json.dumps(early, allow_nan=False)+"\n")
    capacity_path = folder / "top100-runner-capacity.json"
    capacity = json.loads(capacity_path.read_bytes()) if capacity_path.exists() else {}
    track_capacity(capacity, state, events, now, books, clock, advance, observe_exits)
    capacity["sourceRevision"] = revision
    capacity_path.write_text(json.dumps(capacity, allow_nan=False)+"\n")
    breadth_path = folder / "top100-runner-breadth.json"
    breadth = json.loads(breadth_path.read_bytes()) if breadth_path.exists() else {}
    update_breadth(breadth, discovery, manifest["state"]["observations"]["series"],
                   events, revision, clock(), clock, books, advance,
                   retired=tuple(arm for key, arm in BREADTH_KEYS.items() if parked(folder, retired, key)))
    breadth_path.write_text(json.dumps(breadth, allow_nan=False, sort_keys=True)+"\n")
    if not frozen:
        state["sourceRevision"] = revision
        (folder/"top100-runner-audit.json").write_text(json.dumps(dict(build_report(state), runnerCoverage=coverage,
            quoteRetryShadow=retry_report(state["quoteRetryShadow"])), allow_nan=False)+"\n")
        path.write_text(json.dumps(state, allow_nan=False, sort_keys=True)+"\n")
    if not skip_stable:
        write_stable_ab(folder, events, manifest["state"]["observations"]["series"], revision)


if __name__ == "__main__":
    flags = sys.argv[3:]
    gone = next((x.split("=", 1)[1] for x in flags if x.startswith("--retired=")), "")
    main(Path(sys.argv[1]), sys.argv[2], skip_stable="--skip-stable" in flags,
         allow_early="--allow-early" in flags, retired=frozenset(filter(None, gone.split(","))))

"""Public BTC perpetual observations. Each run preserves its inputs alongside a CAS-updated paper ledger."""
import argparse
import hashlib
import json
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

from whale_copy_books import SIGNAL_MAX_AGE, QUOTE_MAX_AGE, apply_funding, new_books, observe, summary
from whale_discovery import SEED, discover

HOUR = 3600000
BTC = "BTC"


def clock():
    return time.time_ns() // 1_000_000


def info(payload):
    request = Request("https://api.hyperliquid.xyz/info", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json", "User-Agent": "Meridian-Paper-Observer/1"})
    with urlopen(request, timeout=12) as response:
        return json.load(response)


def finite(value):
    n = Decimal(str(value))
    if not n.is_finite():
        raise ValueError("nonfinite market value")
    return n


def position(wallet, request):
    result = request({"type": "clearinghouseState", "user": wallet})
    matches = [p["position"]["szi"] for p in result["assetPositions"] if p["position"]["coin"] == BTC]
    if len(matches) > 1:
        raise ValueError("ambiguous BTC position")
    return int(result["time"]), finite(matches[0] if matches else 0)


def extract_fills(raw, start, end):
    if not isinstance(raw, list) or len(raw) >= 2000:
        raise ValueError("fill page may be incomplete")
    unique = {}
    for fill in raw:
        if fill["coin"] != BTC or not start < int(fill["time"]) <= end:
            continue
        row = {k: fill[k] for k in ("time", "tid", "oid", "side", "px", "sz", "startPosition", "dir", "closedPnl", "fee")}
        if row["side"] not in ("A", "B") or finite(row["sz"]) <= 0 or finite(row["px"]) <= 0:
            raise ValueError("invalid leader fill")
        key = str(row["tid"])
        if key in unique and unique[key] != row:
            raise ValueError("conflicting fill ID")
        unique[key] = row
    return sorted(unique.values(), key=lambda row: int(row["time"]))


def reconcile(fills, old, target):
    """Cover every signed quantity transition; do not combine openings from different cycles."""
    changes, qty = [], finite(old)
    for timestamp in sorted({f["time"] for f in fills}):
        pending = [f for f in fills if f["time"] == timestamp]
        while pending:
            match = [f for f in pending if finite(f["startPosition"]) == qty]
            if len(match) != 1:
                return False, "discontinuous or ambiguous leader fills"
            fill = match[0]
            previous = qty
            qty += finite(fill["sz"]) * (1 if fill["side"] == "B" else -1)
            changes.append((previous, qty))
            pending.remove(fill)
    if qty != finite(target):
        return False, "fills disagree with leader snapshot"
    # Same-direction executions can be coalesced. Opposing executions inside
    # a polling interval cannot be priced as if their earlier BBO was known.
    if len({1 if b > a else -1 for a,b in changes}) > 1:
        return False, "multiple execution directions between polls"
    return True, None


def load_candles(now, request):
    boundary = now // HOUR * HOUR
    rows = request({"type":"candleSnapshot","req":{"coin":BTC,"interval":"1h",
                   "startTime":boundary-25*HOUR,"endTime":boundary-1}})
    return {int(r["t"]): str(finite(r["c"])) for r in rows if r["s"] == BTC and r["i"] == "1h"
            and int(r["T"]) == int(r["t"])+HOUR-1 and int(r["T"]) < now and finite(r["c"]) > 0}


def trend_at(rows, signal):
    if signal is None:
        return None
    boundary = signal // HOUR * HOUR
    stamps = range(boundary-20*HOUR,boundary,HOUR)
    if not all(t in rows for t in stamps):
        return None
    closes = [finite(rows[t]) for t in stamps]
    delta = closes[-1] * 20 - sum(closes)
    return int(delta > 0) - int(delta < 0)


def get_quote(request):
    data = request({"type":"l2Book","coin":BTC})
    if data["coin"] != BTC:
        raise ValueError("wrong order book")
    bid, ask = (side[0] for side in data["levels"])
    q = dict(at=int(data["time"]), bid=float(finite(bid["px"])), ask=float(finite(ask["px"])),
             bidSize=float(finite(bid["sz"])), askSize=float(finite(ask["sz"])))
    if not (0 < q["bid"] < q["ask"] and min(q["bidSize"],q["askSize"])>0):
        raise ValueError("invalid order book")
    return q


def funding_receipts(wallets, since, until, request):
    first = (since//HOUR+1)*HOUR
    receipts = {}
    if until < first:
        return [], []
    # The settlement time stamp can follow the UTC hour boundary by milliseconds.
    raw = request({"type":"fundingHistory","coin":BTC,"startTime":first,"endTime":until})
    rates = {int(row["time"]):finite(row["fundingRate"]) for row in raw if row["coin"]==BTC}
    witnesses = []
    for wallet in wallets:
        if not rates or len(receipts) == len(rates):
            break
        payments = request({"type":"userFunding","user":wallet,"startTime":first,"endTime":until})
        for row in payments:
            at = int(row["time"])
            d = row["delta"]
            if d.get("coin") != BTC or at not in rates or at in receipts:
                continue
            qty, rate, cash = map(finite,(d["szi"],d["fundingRate"],d["usdc"]))
            if qty == 0 or rate != rates[at]:
                continue
            # This is the venue-booked cash per signed BTC, including its rounding.
            # A zero rate is usable only with a confirming zero cash transfer.
            cash_per_btc = cash / qty
            if (not rate and cash) or rate * cash_per_btc > 0:
                continue
            receipts[at] = dict(at=at//HOUR*HOUR,rate=float(rate),cashPerBTC=float(cash_per_btc))
            witnesses.append(dict(wallet=wallet,venueTime=at,delta=d))
    return list(receipts.values()), witnesses


def error_text(exc):
    return type(exc).__name__+": "+str(exc)[:180]


def record_retry_after(evidence, exc, now):
    if not isinstance(exc, HTTPError) or exc.code != 429:
        return
    header = exc.headers.get("Retry-After") if exc.headers else None
    if not header:
        return
    try:
        until = (now + int(header) * 1000 if header.isdecimal()
                 else int(parsedate_to_datetime(header).timestamp() * 1000))
    except (ValueError, TypeError, OverflowError):
        return
    evidence["retryAfter"] = max(until, evidence.get("retryAfter", now))


def observation_ready(receipt):
    observed = receipt["observedAt"]
    seed = receipt["observations"].get(SEED)
    quote = receipt["quote"]
    return bool(seed and -3000 <= observed - seed["at"] <= 60_000
                and quote and 0 <= observed - quote["at"] <= QUOTE_MAX_AGE)


def run(state, request=info, now=clock, discovery=discover):
    started = now()
    if not state:
        state.update(version=1,startedAt=started,books=new_books(),leaders={},discovery={})
    if state.get("version")!=1:
        raise ValueError("unsupported ledger version")
    evidence = dict(startedAt=started,observations={},errors=[])
    try:
        roster = discovery(state["discovery"], started)
    except Exception as exc:
        evidence["errors"].append("discovery: "+error_text(exc))
        roster = list(state["leaders"])
    candidates = state["discovery"].get("candidates", {})
    # Retain departed wallets until a flat snapshot is proven. Exit-only observations
    # protect against dropping or reopening exposure during rotation.
    accounts = state["books"]["accounts"].values()
    exposed = [w for account in accounts for w, pos in account["positions"].items() if pos["qty"]]
    pending = [lot for account in accounts for lot in account["pendingFunding"]]
    wallets = list(dict.fromkeys([*roster, *exposed,
        *(w for w,s in state["leaders"].items() if finite(s["qty"])!=0)]))
    latest = {}
    for w in wallets:
        previous = state["leaders"].get(w)
        try:
            stamp, qty = position(w,request)
            if stamp > now()+3000 or now()-stamp>60_000:
                raise ValueError("stale leader snapshot")
            sample = dict(at=stamp,qty=str(qty),fills=[],continuous=False,eventAt=None)
            if previous:
                if stamp < previous["at"]:
                    raise ValueError("regressing leader snapshot")
                try:
                    raw = request(dict(type="userFillsByTime",user=w,startTime=previous["at"],
                                       endTime=stamp,aggregateByTime=False))
                    fills = extract_fills(raw,previous["at"],stamp)
                    sample["fills"]=fills
                    continuous, reason = reconcile(fills,previous["qty"],qty)
                    if stamp - previous["at"] > 20*60_000:
                        continuous, reason = False, "leader samples more than 20 minutes apart"
                    sample["continuous"]=continuous and not previous.get("gap",False)
                    if reason:
                        sample["gap"]=reason
                    if fills and sample["continuous"]:
                        # Earliest fill of this net change anchors admissible entry latency.
                        sample["eventAt"]=int(fills[0]["time"])
                except Exception as exc:
                    sample["gap"]=error_text(exc)
                    sample["continuous"]=False
            latest[w]=sample
        except Exception as exc:
            record_retry_after(evidence, exc, now())
            if previous:
                previous["gap"]=True
            evidence["errors"].append(w+": "+error_text(exc))
    try:
        candles=load_candles(started,request)
    except Exception as exc:
        candles={}
        evidence["errors"].append("candles: "+error_text(exc))
    try:
        since = min([state.get("checkedAt",started), *(lot["at"]-1 for lot in pending)])
        funding_wallets = list(dict.fromkeys([*wallets, *(lot["wallet"] for lot in pending)]))
        receipts,witness=funding_receipts(funding_wallets,since,started,request)
    except Exception as exc:
        receipts,witness=[],[]
        evidence["errors"].append("funding: "+error_text(exc))
    try:
        quote=get_quote(request)
    except Exception as exc:
        record_retry_after(evidence, exc, now())
        quote=None
        evidence["errors"].append("quote: "+error_text(exc))
    observed=now()
    if observed//HOUR!=started//HOUR:
        raise ValueError("observation crossed a funding boundary; retry with new inputs")
    apply_funding(state["books"],receipts,observed)
    evidence.update(quote=quote,candles=candles,fundingWitnesses=witness,observedAt=observed)
    for w,sample in latest.items():
        direction=trend_at(candles,sample["eventAt"])
        candidate=candidates.get(w,{})
        eligible=w in roster and bool(candidate.get("paperEligible"))
        last_fill=max((int(f["time"]) for f in sample["fills"]),default=0)
        safe_quote=quote if quote and quote["at"]>=last_fill else None
        books = state["books"]["accounts"]
        cursors = {name:len(account["fills"]) for name,account in books.items()}
        evt=observe(state["books"],w,observed,float(finite(sample["qty"])),safe_quote,direction,
                    continuous=sample["continuous"],event_at=sample["eventAt"],eligible=eligible)
        evidence["observations"][w]=dict(sample,decision=evt,eligible=eligible,trend=direction,
                                         paperFills={name:a["fills"][cursors[name]:] for name,a in books.items()})
        state["leaders"][w]=dict(qty=sample["qty"],at=sample["at"])
    for w in list(state["leaders"]):
        if w not in wallets:
            del state["leaders"][w]
            state["books"]["leaders"].pop(w,None)
    evidence["seedSampled"] = SEED in latest
    state.update(checkedAt=observed,summary=summary(state["books"]),latestErrors=evidence["errors"])
    return evidence


def update_signal_history(state, evidence, filename):
    history = state.setdefault("signalHistory", dict(since=evidence["startedAt"], entries=0, timely=0))
    events = []
    for wallet, sample in evidence["observations"].items():
        decision = sample["decision"]
        if (not decision["eligible"] or not sample["continuous"] or not sample["fills"]
                or decision["action"] not in ("open", "flip", "close", "add", "reduce")):
            continue
        detected = evidence["observedAt"] - sample["eventAt"]
        if decision["action"] in ("open", "flip"):
            history["entries"] += 1
            if 0 <= detected <= SIGNAL_MAX_AGE:
                history["timely"] += 1
        events.append(dict(wallet=wallet, eventAt=sample["eventAt"], observedAt=evidence["observedAt"],
                           receipt=filename, action=decision["action"], before=decision["before"],
                           after=decision["after"], decisions=decision["decisions"]))
    if events:
        events.sort(key=lambda event:(event["eventAt"],event["wallet"]))
        history.setdefault("first", events[0])
        history["latest"] = events[-1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger",type=Path)
    parser.add_argument("receipt",type=Path)
    args=parser.parse_args()
    state=json.loads(args.ledger.read_text()) if args.ledger.exists() else {}
    evidence=run(state)
    update_signal_history(state, evidence, args.receipt.name)
    evidence["previousReceipt"]=state.get("receiptSHA256")
    raw=json.dumps(evidence,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    args.receipt.parent.mkdir(parents=True,exist_ok=True)
    args.receipt.write_bytes(raw)
    state["receiptSHA256"]=hashlib.sha256(raw).hexdigest()
    state["receiptFile"]=args.receipt.name
    args.ledger.write_text(json.dumps(state,separators=(",",":"),allow_nan=False)+"\n")
    print("Wallets sampled:",len(evidence["observations"]),"errors:",len(evidence["errors"]))


if __name__=="__main__":
    main()

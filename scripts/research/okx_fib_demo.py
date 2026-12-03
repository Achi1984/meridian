"""Four closed-candle BTC retracement strategies sharing one OKX demo position."""
import base64
import json
import os
import subprocess
import time
from decimal import Decimal as D

from okx_demo_preflight import INSTRUMENT, NAMES, VenueError, check, get, request
from okx_demo_round_trip import SIZE, ORDER
from okx_filter_demo import funding_between_orders, quote, read_order

FRAMES = {"4H": 240, "1H": 60, "30m": 30, "15m": 15}
ACTIVE_FRAME = "15m"
ARCHIVED = "Archiviert – keine neuen Einstiege"
FEE = D(".0005")
RESOURCE = "repos/Achi1984/meridian/contents/fib-demo.json"
BRANCH = "paper-dashboard-data"


def api(*args):
    return subprocess.check_output(["gh", "api", *args], text=True).strip()


def retain_decisions(data, observed_at):
    """Keep changes on the paper signal before the rolling frame is replaced."""
    if not isinstance(observed_at, int) or observed_at <= 0:
        return
    for trade in data["paper"]:
        observation = data["frames"].get(trade["frame"], {})
        reason = observation.get("decision")
        if observation.get("bar") != trade["bar"] or not reason:
            continue
        events = trade.setdefault("decisions", [])
        if not events or events[-1]["reason"] != reason:
            events.append({"reportedAt": observed_at, "reason": reason})


def fill_time(receipt):
    value = receipt.get("fillTime")
    if isinstance(value, str) and value.isascii() and value.isdecimal() and 0 < int(value) < 8640000000000000:
        return int(value)
    return None


class Journal:
    def __init__(self):
        # Listing distinguishes a missing journal from a failed network/auth request.
        self.sha = api(RESOURCE.rsplit("/", 1)[0]+"?ref="+BRANCH, "--jq",
                       '.[] | select(.name=="fib-demo.json") | .sha')
        self.data = {"instrument": INSTRUMENT, "frames": {}, "demo": [], "paper": []}
        if self.sha:
            blob = json.loads(api(RESOURCE+"?ref="+BRANCH))
            if blob["sha"] != self.sha:
                raise ValueError("journal changed")
            self.data = json.loads(base64.b64decode(blob["content"]))
            if self.data["instrument"] != INSTRUMENT:
                raise ValueError("journal instrument mismatch")
            retain_decisions(self.data, self.data.get("asOf"))

    def save(self):
        self.data["asOf"] = int(time.time()*1000)
        retain_decisions(self.data, self.data["asOf"])
        encoded = base64.b64encode(json.dumps(self.data).encode()).decode()
        args = ["-f", "sha="+self.sha] if self.sha else []
        self.sha = api("-X", "PUT", RESOURCE, "-f", "branch="+BRANCH, "-f", "content="+encoded,
                       "-f", "message=Update Fibonacci demo observations", *args, "--jq", ".content.sha")


def candles(keys, frame):
    rows = get("/api/v5/market/candles", keys, instId=INSTRUMENT, bar=frame, limit="100")
    bars = sorted((int(r[0]), *map(D, r[1:5])) for r in rows if r[8] == "1")
    interval = FRAMES[frame]*60000
    age = int(time.time()*1000)-bars[-1][0]-interval if bars else -1
    if (len(bars)<26 or not 0<=age<interval or
            any(b[0]-a[0]!=interval for a,b in zip(bars,bars[1:])) or
            any(not 0<l<=min(o,c)<=max(o,c)<=h for _,o,h,l,c in bars)):
        raise ValueError("incomplete "+frame+" market data")
    return bars


def worthwhile(entry, stop, target, sign):
    cost = (entry+target)*FEE
    return (target-entry)*sign-cost >= D("1.5")*((entry-stop)*sign+(entry+stop)*FEE) and (entry-stop)*sign>0


def signal(bars, tick):
    # Anchor on the preceding 24 bars. The next two bars form pullback and confirmation.
    leg, pull, confirm = bars[-26:-2], bars[-2], bars[-1]
    top = max(leg, key=lambda b:b[2])
    base = min(leg, key=lambda b:b[3])
    if top[0] == base[0]:
        return
    width = top[2]-base[3]
    long = top[0]>base[0]
    extreme = top[2] if long else base[3]
    sign = 1 if long else -1
    depth = sign*(extreme-pull[4])
    if not width*D(".5") <= depth <= width*D(".618"):
        return
    if sign*(extreme-confirm[4]) >= width*D(".5"):
        return
    if max(pull[2],confirm[2])>=top[2] or min(pull[3],confirm[3])<=base[3]:
        return
    stop = min(pull[3],confirm[3])-tick if long else max(pull[2],confirm[2])+tick
    if worthwhile(confirm[4],stop,extreme,sign):
        return dict(side="buy" if long else "sell", entry=str(confirm[4]), stop=str(stop), target=str(extreme))


def trend_filter_passes(bars, frame, side):
    """Compare the last completed higher-timeframe close to its 12-close mean."""
    interval = FRAMES[frame] * 60000
    multiple = 6 if frame == "4H" else 4
    period = multiple * interval
    # candles() supplies consecutive closed bars. Ignore incomplete edge groups.
    closes = [bar[4] for i, bar in enumerate(bars)
              if i >= multiple-1 and (bar[0]+interval) % period == 0]
    if len(closes) < 12:
        return None
    offset = 12 * closes[-1] - sum(closes[-12:])
    return offset > 0 if side == "buy" else offset < 0


def scan_gap(previous, bars, interval, tick):
    """Audit skipped closes using only data available at each close."""
    if previous is None:
        return None
    latest = bars[-1][0]
    if latest <= previous or (latest - previous) % interval:
        raise ValueError("invalid Fibonacci scan cursor")
    missed = (latest - previous) // interval - 1
    if missed == 0:
        return None
    checked = longs = shorts = 0
    for end in range(25, len(bars) - 1):
        if bars[end][0] <= previous:
            continue
        setup = signal(bars[end-25:end+1], tick)
        checked += 1
        if setup:
            longs += int(setup["side"] == "buy")
            shorts += int(setup["side"] == "sell")
    return dict(previousBar=previous, throughBar=latest-interval, missed=missed,
                checked=checked, unavailable=missed-checked, longs=longs, shorts=shorts)


def paper_exit(side, opening, high, low, stop, target):
    # A gap establishes the first price. For an ambiguous intrabar path use the stop.
    if side == "buy":
        if opening >= target:
            return target, "target"
        if low <= stop:
            return min(opening, stop), "stop"
        if high >= target:
            return target, "target"
    else:
        if opening <= target:
            return target, "target"
        if high >= stop:
            return max(opening, stop), "stop"
        if low <= target:
            return target, "target"


def close_paper(result, price, entry, sign, candle_at=None, reason=None):
    result.update(state="closed", exit=str(price),
                  net=str(SIZE*((price-entry)*sign-(price+entry)*FEE)))
    if candle_at is not None and reason is not None:
        result.update(exitCandleAt=candle_at, exitReason=reason)


def mark_paper(trade, bars, interval):
    if trade["state"] != "open":
        return
    variant = trade.get("breakEven1R")
    timed = trade.get("fourBarExit")
    if bars[0][0] > trade["next"]:
        trade["state"] = "data_gap"
        if variant and variant["state"] == "open":
            variant["state"] = "data_gap"
        if timed and timed["state"] == "open":
            timed["state"] = "data_gap"
        return
    entry, stop, target = (D(trade[key]) for key in ("entry", "stop", "target"))
    sign = 1 if trade["side"] == "buy" else -1
    for t, opening, high, low, close in bars:
        if t < trade["next"]:
            continue
        trade["next"] = t + interval
        if variant and variant["state"] == "open":
            variant_stop = entry if variant["armed"] else stop
            result = paper_exit(trade["side"], opening, high, low, variant_stop, target)
            if result is not None:
                price, reason = result
                close_paper(variant, price, entry, sign, t, reason)
            elif (close-entry)*sign >= abs(entry-stop):
                # A confirming close arms the tighter stop for the following bar.
                variant["armed"] = True
        result = paper_exit(trade["side"], opening, high, low, stop, target)
        if timed and timed["state"] == "open":
            if timed.get("exitPending"):
                # The exit was decided at the preceding close. Respect a target gap.
                timed_price = min(opening,target) if sign == 1 else max(opening,target)
                close_paper(timed, timed_price, entry, sign, t, "four_bar_loss")
                timed["early"] = True
            elif result is not None:
                price, reason = result
                close_paper(timed, price, entry, sign, t, reason)
            elif t == trade["bar"] + 4*interval and sign*(close-entry) < 0:
                timed["exitPending"] = True
        if result is not None:
            price, reason = result
            close_paper(trade, price, entry, sign, t, reason)
            break


def reported_fields(row, fields):
    return {key: row[key] for key in fields if row.get(key) is not None and str(row[key]).strip()}


def reconcile(keys, trade):
    trade.pop("venueCheck", None)
    venue_trigger_confirmed = True
    row = read_order(keys,trade["id"],trade["side"],False)
    if row is None:
        trade["venueCheck"] = {"at":int(time.time()*1000), "entry":"unavailable"}
        return  # Ambiguous submission stays reserved. Never resend or claim a fill.
    if row["state"]=="canceled":
        if D(row["accFillSz"])!=0:
            raise ValueError("partial canceled order")
        trade["state"]="unfilled"
        return
    if D(row["accFillSz"])!=SIZE or row["feeCcy"]!="USDC":
        raise ValueError("unexpected entry fill")
    trade.update(state="filled",fill=row["avgPx"],entryOrder=row["ordId"])
    entry_time = fill_time(row)
    if entry_time is not None:
        trade["entryFillAt"] = entry_time
    try:
        algo, = get("/api/v5/trade/order-algo",keys,algoClOrdId=trade["id"]+"P")
    except VenueError as exc:
        if exc.code!="51603":
            raise
        cid=trade["id"]+"P"
        positions=get("/api/v5/account/positions",keys,instId=INSTRUMENT)
        active=any(p["instId"]==INSTRUMENT and D(p["pos"])!=0 for p in positions)
        trade["protection"]="unavailable"
        trade["venueCheck"]={"at":int(time.time()*1000), "protection":"unavailable",
                             "instrumentPosition":"open" if active else "flat"}
        history=get("/api/v5/trade/orders-algo-history",keys,ordType="oco",instType="FUTURES",
                    instId=INSTRUMENT,state="effective",limit="100")
        matched=[a for a in history if a.get("instId")==INSTRUMENT and a.get("algoClOrdId")==cid]
        if len(matched)==1:
            algo=matched[0]
        else:
            attached={a["attachAlgoId"] for a in row.get("attachAlgoOrds",[]) if
                      a.get("attachAlgoClOrdId")==cid and a.get("attachAlgoId")}
            exits=get("/api/v5/trade/orders-history",keys,instType="FUTURES",instId=INSTRUMENT,limit="100")
            linked=[o for o in exits if o.get("instId")==INSTRUMENT and o.get("state")=="filled" and
                    (o.get("algoClOrdId")==cid or o.get("algoId") in attached)]
            if len(linked)!=1:
                return
            algo=dict(instId=INSTRUMENT,algoId=linked[0].get("algoId"),algoClOrdId=cid,
                      state="effective",ordIdList=[linked[0]["ordId"]])
            venue_trigger_confirmed = False
        trade["venueCheck"]["protection"]="effective"
    if algo["instId"]!=INSTRUMENT or algo["algoClOrdId"]!=trade["id"]+"P":
        raise ValueError("exit identity mismatch")
    config_fields = ("tpTriggerPx", "tpTriggerPxType", "slTriggerPx", "slTriggerPxType")
    previous_trigger = trade.pop("okxExitTrigger", {})
    configuration = reported_fields(previous_trigger, config_fields)
    configuration.update(reported_fields(trade.get("okxExitConfig", {}), config_fields))
    configuration.update(reported_fields(algo, config_fields))
    if configuration:
        trade["okxExitConfig"] = configuration
    trigger_fields = ("algoId", "algoClOrdId", "state", "triggerTime", "actualPx",
                      "actualSide", "actualSz", "actualOrdType")
    trigger = {}
    previous_algo_id = previous_trigger.get("algoId")
    current_algo_id = algo.get("algoId")
    if (previous_trigger.get("state") == "effective" and
            previous_trigger.get("algoClOrdId") == algo["algoClOrdId"] and
            not (previous_algo_id and current_algo_id and previous_algo_id != current_algo_id)):
        trigger = reported_fields(previous_trigger, trigger_fields)
    if venue_trigger_confirmed and algo["state"] == "effective":
        trigger.update(reported_fields(algo, trigger_fields))
    if trigger:
        trade["okxExitTrigger"] = trigger
    trade["protection"]=algo["state"]
    if algo["state"]!="effective":
        positions=get("/api/v5/account/positions",keys,instId=INSTRUMENT)
        active=[p for p in positions if p["instId"]==INSTRUMENT and D(p["pos"])!=0]
        ticker,=get("/api/v5/market/ticker",keys,instId=INSTRUMENT)
        if ticker["instId"]!=INSTRUMENT:
            raise ValueError("ticker instrument mismatch")
        trade["venueCheck"] = {
            "at":int(time.time()*1000), "protection":algo["state"],
            "instrumentPosition":"open" if active else "flat",
            "last":ticker["last"], "lastAt":int(ticker["ts"]),
            "tpTrigger":algo.get("tpTriggerPx"), "tpBasis":algo.get("tpTriggerPxType"),
            "slTrigger":algo.get("slTriggerPx"), "slBasis":algo.get("slTriggerPxType")
        }
        return
    ids=algo.get("ordIdList") or [algo.get("ordId")]
    if len(ids)!=1 or not ids[0]:
        return
    close, = get(ORDER,keys,instId=INSTRUMENT,ordId=ids[0])
    if (close["state"]=="filled" and close["instId"]==INSTRUMENT and close["ordId"]==ids[0]
            and close["side"]==({"buy":"sell","sell":"buy"}[trade["side"]])
            and D(close["accFillSz"])==SIZE and close["feeCcy"]=="USDC"):
        exit_time = fill_time(close)
        if exit_time is not None:
            trade["exitFillAt"] = exit_time
        trade["okxExitFill"] = {
            "ordId": close["ordId"], "avgPx": close["avgPx"],
            "fillTime": exit_time
        }
        trade.update(state="closed",exit=close["avgPx"],exitOrder=close["ordId"],
                     entryFeeUSDC=row["fee"],exitFeeUSDC=close["fee"],grossUSDC=close["pnl"],afterFees=str(D(close["pnl"])+D(close["fee"])+D(row["fee"])))


def execute(keys, journal, trade, entry_quote):
    if trade["frame"] != ACTIVE_FRAME:
        raise ValueError(ARCHIVED)
    price = entry_quote["ask" if trade["side"] == "buy" else "bid"]
    interval = FRAMES[trade["frame"]] * 60000
    signal_close = trade["bar"] + interval
    expires = min(entry_quote["time"] + 5000, signal_close + min(interval, 2 * QUARTER))
    cid="MerFib"+trade["frame"]+str(trade["bar"])
    order=dict(id=cid,frame=trade["frame"],side=trade["side"],state="reserved",bar=trade["bar"],
               stop=trade["stop"],target=trade["target"],reservedAt=int(time.time()*1000),
               entryQuote=dict(entry_quote), limitPrice=price, expiresAt=expires)
    journal.data["demo"].append(order)
    journal.save()
    body=dict(instId=INSTRUMENT,tdMode="cross",clOrdId=cid,side=trade["side"],ordType="ioc",
              sz=str(SIZE),px=str(price),attachAlgoOrds=[dict(attachAlgoClOrdId=cid+"P",
              tpTriggerPx=trade["target"],tpOrdPx="-1",slTriggerPx=trade["stop"],slOrdPx="-1")])
    checked_at = int(time.time()*1000)
    if not signal_close <= entry_quote["time"] <= checked_at < expires:
        # No request was attempted. Release only this reservation, keeping evidence on its paper signal.
        trade["lastSkippedEntry"] = {"checkedAt": checked_at, "entryQuote": dict(entry_quote),
                                     "limitPrice": price, "expiresAt": expires}
        journal.data["demo"].remove(order)
        journal.data["frames"][trade["frame"]]["decision"] = "Preisangebot oder Einstiegsfenster abgelaufen"
        journal.save()
        return
    try:
        ack,=request("POST",ORDER,keys,json.dumps(body),expires)
    except VenueError as exc:
        # Explicit request rejection or order expiry; other errors leave the reservation ambiguous.
        if exc.code in ("1", "50036", "50037"):
            order.update(state="rejected", venueCode=exc.code, reason=str(exc))
            journal.save()
        raise
    if ack.get("clOrdId")!=cid or ack.get("sCode")!="0":
        raise ValueError("unconfirmed entry")
    time.sleep(2)
    reconcile(keys,order)
    journal.save()


def scan_delays(previous, bar, interval, observed_at):
    """Durations for the most recent 24 closes. None marks a skipped close."""
    history = []
    prior = previous.get("bar")
    if isinstance(prior, int) and bar > prior and (bar - prior) % interval == 0:
        history = previous.get("scanDelaysMs", [])
        if not history and isinstance(previous.get("firstScannedAt"), int):
            history = [previous["firstScannedAt"] - prior - interval]
        skipped = min(23, (bar - prior) // interval - 1)
        history = history[-23:] + [None] * skipped
    return (history + [observed_at - bar - interval])[-24:]


def scan(keys, journal):
    data=journal.data
    contracts=get("/api/v5/account/instruments",keys,instType="FUTURES",instId=INSTRUMENT)
    contract,=contracts
    tick=D(contract["tickSz"])
    candidates=[]
    for frame,minutes in FRAMES.items():
        bars=candles(keys,frame)
        interval=minutes*60000
        for trade in data["paper"]:
            if trade["frame"]==frame:
                mark_paper(trade,bars,interval)
        ts=bars[-1][0]
        if frame == "15m":
            data["valuation"] = {"price": str(bars[-1][4]), "closeMs": ts + interval,
                                 "sizeBTC": str(SIZE), "feeRate": str(FEE)}
        if data["frames"].get(frame,{}).get("bar")==ts:
            if frame != ACTIVE_FRAME:
                data["frames"][frame]["decision"] = ARCHIVED
            continue
        previous=data["frames"].get(frame,{})
        gap=scan_gap(previous.get("bar"),bars,interval,tick)
        setup=signal(bars,tick)
        data["frames"][frame]={"bar":ts,"signal":setup["side"] if setup else "wait",
                             "firstScannedAt":int(time.time()*1000)}
        current = data["frames"][frame]
        current["scanDelaysMs"] = scan_delays(previous, ts, interval, current["firstScannedAt"])
        last_gap=gap or previous.get("lastScanGap")
        if last_gap:
            data["frames"][frame]["lastScanGap"]=last_gap
        if frame != ACTIVE_FRAME:
            current["decision"] = ARCHIVED
            continue
        if setup and not any(t["frame"]==frame and t["state"]=="open" for t in data["paper"]):
            trade=dict(**setup,frame=frame,bar=ts,next=ts+interval,state="open",
                       breakEven1R={"state":"open","armed":False})
            trade["higherTrendPass"] = trend_filter_passes(bars, frame, setup["side"])
            data["paper"].append(trade)
    for trade in data["demo"]:
        if trade["state"] in ("reserved","filled"):
            reconcile(keys,trade)
            journal.save()
    for trade in reversed(data["paper"]):
        if trade["frame"] != ACTIVE_FRAME:
            continue
        observation=data["frames"][trade["frame"]]
        if observation["bar"] != trade["bar"] or trade["state"] != "open":
            continue
        if any(d["bar"]==trade["bar"] and d["frame"]==trade["frame"] for d in data["demo"]):
            observation["decision"]="Order bereits erfasst"
        elif entry_age(trade, int(time.time()*1000)) is None:
            observation["decision"]="Einstiegsfenster abgelaufen"
        else:
            candidates.append(trade)
    journal.save()
    if not candidates:
        return
    blocked = (any(t["state"] in ("reserved","filled") for t in data["demo"])
               or any(D(p["pos"]) for p in get("/api/v5/account/positions",keys,instId=INSTRUMENT))
               or bool(get("/api/v5/trade/orders-pending",keys,instId=INSTRUMENT)))
    if blocked:
        for trade in candidates:
            data["frames"][trade["frame"]]["decision"]="Gemeinsamer Handelsplatz belegt"
        journal.save()
        return
    check(keys)
    rows=get("/api/v5/market/candles",keys,instId=INSTRUMENT,bar="15m",limit="4")
    book,bid,ask=quote(keys)
    for trade in candidates:
        price=ask if trade["side"]=="buy" else bid
        entry_quote = {"time": int(book["ts"]), "bid": str(bid), "ask": str(ask)}
        if "firstEntryQuote" not in trade:
            trade["firstEntryQuote"] = entry_quote
        reason=entry_decision(trade, rows, price, int(time.time()*1000))
        data["frames"][trade["frame"]]["decision"]=reason
        if reason=="Einstieg freigegeben":
            execute(keys,journal,trade,entry_quote)
            break
    journal.save()


QUARTER = 15 * 60000


def entry_age(trade, now):
    interval = FRAMES[trade["frame"]] * 60000
    age = now - (trade["bar"] + interval)
    if 0 <= age < min(interval, 2 * QUARTER):
        return age


def entry_decision(trade, rows, price, now):
    age = entry_age(trade, now)
    if age is None:
        return "Einstiegsfenster abgelaufen"
    close = now - age
    current = close + (age // QUARTER) * QUARTER
    bars = sorted((int(r[0]), *map(D, r[1:5]), r[8]) for r in rows if int(r[0]) >= close)
    if ([b[0] for b in bars] != list(range(close, current + 1, QUARTER))
            or any(b[5] != ("0" if b[0] == current else "1") for b in bars)
            or any(not 0 < l <= min(o,c) <= max(o,c) <= h for _,o,h,l,c,_ in bars)):
        return "Wartet auf aktuelle 15-min-Kursdaten"
    sign = 1 if trade["side"] == "buy" else -1
    stop, target = D(trade["stop"]), D(trade["target"])
    lower, upper = sorted((stop, target))
    if any(l <= lower or h >= upper for _,_,h,l,_,_ in bars):
        return "Stop oder Ziel bereits berührt"
    if age >= QUARTER:
        _, opening, _, _, closing, _ = bars[-2]
        if min(sign*(closing-opening), sign*(closing-D(trade["entry"])), sign*(price-D(trade["entry"]))) <= 0:
            return "Später Einstieg ohne erneute Bestätigung"
    if not worthwhile(price, stop, target, sign):
        return "Chance/Risiko nach Gebühren zu gering"
    return "Einstieg freigegeben"


def reconcile_closed_funding(keys, journal):
    for trade in journal.data["demo"]:
        if trade["state"] != "closed" or trade.get("demoNetUSDC") is not None:
            continue
        opened = trade.get("entryFillAt") or trade.get("reservedAt")
        if not opened or not trade.get("entryOrder") or not trade.get("exitOrder"):
            continue
        funding = funding_between_orders(keys, {**trade, "openedMs": opened})
        if funding is not None:
            trade.update(fundingUSDC=str(funding), demoNetUSDC=str(D(trade["afterFees"])+funding))
            journal.save()


def main():
    keys = tuple(os.environ[n] for n in NAMES)
    journal = Journal()
    scan(keys, journal)
    reconcile_closed_funding(keys, journal)


if __name__=="__main__":
    main()

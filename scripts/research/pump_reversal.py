"""Forward-only USDT perpetual pump reversal experiment. No order endpoints."""
import time
from concurrent.futures import ThreadPoolExecutor
from math import isfinite
from statistics import median
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json

from okx_rejection_paper import read

BAR = 900_000
DAY = 96 * BAR
FEE = .0008
RISK = 1.0
CAP = 100.0


def binance(path, **params):
    url = "https://fapi.binance.com/fapi/v1/" + path + "?" + urlencode(params)
    with urlopen(Request(url, headers={"User-Agent": "Meridian-paper"}), timeout=8) as response:
        return json.load(response)


def now():
    return int(time.time()*1000)


def rank(venue, discoveries=None, routes=None):
    if venue == "Binance":
        live = {r["symbol"] for r in binance("exchangeInfo")["symbols"]
                if r["status"] == "TRADING" and r["contractType"] == "PERPETUAL" and r["quoteAsset"] == "USDT"}
        rows = [(r["symbol"], r["openPrice"], r["lastPrice"], r["closeTime"], 1)
                for r in binance("ticker/24hr") if r["symbol"] in live]
    else:
        live = {r["instId"]:float(r["ctVal"]) for r in read("public/instruments", instType="SWAP")
                if r["state"] == "live" and r["ctType"] == "linear" and r["settleCcy"] == "USDT"
                and r["ctValCcy"] == r["instId"].split("-")[0]}
        rows = [(r["instId"], r["open24h"], r["last"], r["ts"], live[r["instId"]])
                for r in read("market/tickers", instType="SWAP") if r["instId"] in live]
    ranked = []
    for sym, opening, last, stamp, unit in rows:
        if opening and last and float(opening)>0 and -2000 <= now()-int(stamp) < 180000:
            gain = float(last)/float(opening)-1
            if venue == "OKX" and discoveries:
                key = sym.removesuffix("-USDT-SWAP") + "USDT"
                hint = discoveries.get(key)
                if hint:
                    route = routes[key]
                    route["contract"] = sym
                    if now()-hint["at"] >= BAR:
                        route["status"] = "staleDiscovery"
                    elif abs(float(last)/hint["price"]-1) > .05:
                        route["status"] = "priceMismatch"
                    else:
                        route.update(status="matched", okxPrice=float(last), unit=unit, okxGain=gain)
            if gain >= .30:
                ranked.append((gain, sym, unit, float(last), int(stamp)))
    return sorted(ranked, reverse=True)[:20]


def independent_watch(state):
    """CoinGecko observations are discovery evidence only, never simulated fills."""
    url = "https://api.coingecko.com/api/v3/derivatives/exchanges/binance_futures?include_tickers=unexpired"
    with urlopen(Request(url, headers={"User-Agent": "Meridian-paper"}), timeout=12) as response:
        rows = json.load(response)["tickers"]
    at = now()
    fresh = [r for r in rows if r.get("target") == "USDT" and r.get("contract_type") == "perpetual"
             and r["symbol"].endswith("USDT") and r.get("last_traded")
             and -2000 <= at-int(r["last_traded"])*1000 < BAR]
    if not fresh:
        raise ValueError("no fresh CoinGecko Binance perpetual observations")
    gainers = sorted((r for r in fresh if float(r.get("h24_percentage_change") or 0)>=30),
                     key=lambda r: float(r["h24_percentage_change"]), reverse=True)[:20]
    seen = state.setdefault("watchHistory", {})
    for row in gainers:
        sym = row["symbol"]
        item = seen.setdefault(sym, dict(firstSeen=at))
        item.update(lastSeen=at, dataAt=int(row["last_traded"])*1000,
                    gainPct=float(row["h24_percentage_change"]), price=float(row["last"]),
                    turnover24hUSD=float((row.get("converted_volume") or {}).get("usd") or 0))
    state["independentWatch"] = dict(source="CoinGecko", observedAt=at, instruments=len(fresh),
                                     symbols=[r["symbol"] for r in gainers])


def candles(venue, symbol, end):
    if venue == "Binance":
        rows = binance("klines", symbol=symbol, interval="15m", endTime=end-1, limit=25)
    else:
        rows = [r for r in read("market/history-candles", instId=symbol, bar="15m", after=end, limit=25)
                if r[-1] == "1"]
    data = {int(r[0]):tuple(float(r[i]) for i in (1,2,3,4,7)) for r in rows}
    bars = [data[end-i*BAR] for i in range(21,0,-1)]
    if not all(all(map(isfinite,b)) and 0<b[2]<=min(b[0],b[3])<=max(b[0],b[3])<=b[1]
               and b[4]>=0 for b in bars):
        raise ValueError("invalid bars")
    return bars


def book(venue, symbol, unit, end):
    if venue == "Binance":
        row = binance("depth", symbol=symbol, limit=5)
        stamp = int(row["T"])
    else:
        row = read("market/books", instId=symbol, sz=1)[0]
        stamp = int(row["ts"])
    bid, bq = map(float,row["bids"][0][:2])
    ask, aq = map(float,row["asks"][0][:2])
    received = now()
    if not (0<bid<=ask and min(bq,aq,unit)>0 and stamp>=end and -2000<=received-stamp<=10000):
        raise ValueError("stale or invalid book")
    return dict(at=stamp, observedAt=received, bid=bid, ask=ask, bidQty=bq*unit, askQty=aq*unit)


def settle(venue, symbol, leg):
    if venue == "Binance":
        rows = binance("fundingRate", symbol=symbol, startTime=leg["entryAt"], endTime=leg["exitAt"], limit=100)
    else:
        rows = read("public/funding-rate-history", instId=symbol, limit=100)
        if not rows or min(int(r["fundingTime"]) for r in rows)>leg["entryAt"]:
            raise ValueError("incomplete funding history")
    # Entry notional used where settlement mark price is unavailable.
    funding = 0.0
    estimated = False
    for row in rows:
        if leg["entryAt"] < int(row["fundingTime"]) <= leg["exitAt"]:
            mark = row.get("markPrice")
            estimated |= not bool(mark)
            funding += leg["qty"]*float(mark or leg["entry"])*float(row.get("realizedRate") or row["fundingRate"])
    leg.update(funding=funding, estimatedFunding=estimated, net=leg["beforeFunding"]+funding)


def enter(event, arm, quote, stop):
    if not quote:
        event[arm] = dict(status="noQuote")
        return
    entry = quote["bid"]
    if stop <= entry:
        event[arm] = dict(status="invalidated")
        return
    qty = min(CAP/entry, RISK/(stop-entry+FEE*(entry+stop)))
    if qty > quote["bidQty"]:
        event[arm] = dict(status="insufficientDepth")
        return
    event[arm] = dict(status="open", entry=entry, entryAt=quote["observedAt"], stop=stop,
                      qty=qty, target=max(0,entry-2*(stop-entry)), entryBook=quote)


def advance(event, bars, end, quote, *, allow_entries=True):
    o,h,l,c,v = bars[-1]
    contiguous = end-event["cursor"] == BAR
    event["cursor"] = end
    if not contiguous:
        event["gaps"] = event.get("gaps",0)+1
        event.pop("twoCloseSetup",None)
        event.pop("failedHigh",None)
        if "breakAt" in event and "retest" not in event:
            event["retest"] = dict(status="gap")
    for arm in ("direct","retest","twoCloses"):
        leg = event.get(arm,{})
        if leg.get("status") != "open" or not quote:
            continue
        price = quote["ask"]
        reason = ("stop" if price>=leg["stop"] else "target" if price<=leg["target"] else
                  "timeout" if quote["observedAt"]-leg["entryAt"]>=16*BAR else None)
        if reason and quote["askQty"]>=leg["qty"]:
            leg.update(status="closed", exitAt=quote["observedAt"], exitBook=quote, reason=reason,
                       beforeFunding=leg["qty"]*(leg["entry"]-price-FEE*(leg["entry"]+price)))
    if not allow_entries or end-event["start"]>DAY or end==event["start"]:
        return
    candidate = event.get("twoCloseSetup")
    if candidate and "twoCloses" not in event:
        if h > candidate["stop"]:
            event.pop("twoCloseSetup")
        elif c < candidate["level"]:
            if candidate.get("firstClose") == end-BAR:
                enter(event, "twoCloses", quote, candidate["stop"])
                event["twoCloses"].update(signalAt=end, level=candidate["level"])
                event.pop("twoCloseSetup")
            else:
                candidate["firstClose"] = end
        else:
            candidate.pop("firstClose", None)
    if "breakAt" in event:
        age=end-event["breakAt"]
        if "retest" not in event:
            if age>4*BAR or c>=event["stop"]:
                event["retest"]=dict(status="expired")
            elif h>=event["level"] and c<event["level"] and c<o:
                enter(event,"retest",quote,max(h,event["level"]))
        return
    peak=event.get("failedHigh")
    if peak and h>peak["stop"]:
        peak=None
        event.pop("failedHigh")
    if peak and c<peak["level"] and c<o and v>=1.5*median(b[4] for b in bars[:-1]):
        event.update(breakAt=end,level=peak["level"],stop=peak["stop"])
        enter(event,"direct",quote,peak["stop"])
    elif h>=max(b[1] for b in bars[-5:-1]) and c<max(b[1] for b in bars[-5:-1]) and c<o:
        event["failedHigh"]=dict(stop=h, level=min(b[2] for b in bars[-5:-1]), at=end)
        if "twoCloses" not in event:
            event["twoCloseSetup"] = dict(event["failedHigh"])


def venue_scan(venue, prior, end, discoveries=None, *, allow_entries=True):
    state=prior
    errors={}
    events=state.setdefault("events",[])
    try:
        routes = {sym:dict(status="noCurrentMatch", source=hint["source"], dataAt=hint["at"])
                  for sym,hint in (discoveries or {}).items()}
        ranked=rank(venue, discoveries, routes)
        if venue == "Binance":
            state["discoveries"] = {sym:dict(price=last, at=stamp, source="Binance")
                                    for _,sym,_,last,stamp in ranked}
        else:
            state["routes"] = routes
        state["rankAt"]=now()
    except Exception as exc:
        ranked=[]
        state.pop("routes", None)
        state.pop("discoveries", None)
        errors["ranking"]=str(exc)[:140]
        if venue == "Binance":
            try:
                independent_watch(state)
                state["discoveries"] = {
                    sym:dict(price=state["watchHistory"][sym]["price"], at=state["watchHistory"][sym]["dataAt"],
                             source="CoinGecko")
                    for sym in state["independentWatch"]["symbols"] if state["watchHistory"][sym]["price"]>0}
            except Exception as observation_error:
                errors["independentWatch"]=str(observation_error)[:140]
    active={e["symbol"] for e in events if end-e["start"]<=DAY or
            any(e.get(a,{}).get("status")=="open" for a in ("direct","retest","twoCloses"))}
    candidates={sym:(gain,unit) for gain,sym,unit,_,_ in ranked if sym not in active}
    for route in state.get("routes", {}).values():
        if route["status"] == "matched" and route["contract"] not in active:
            candidates.setdefault(route["contract"], (route["okxGain"], route["unit"]))
    for sym,(gain,unit) in candidates.items():
        events.append(dict(symbol=sym,gain24h=gain,unit=unit,start=end,cursor=end-BAR))
    for sym,route in state.get("routes", {}).items():
        if route["status"] == "matched":
            event = next(e for e in reversed(events) if e["symbol"] == route["contract"])
            event.setdefault("crossDiscovery",dict(symbol=sym, source=route["source"], firstSeen=now()))
    def update(e):
        sym=e["symbol"]
        try:
            if end>e["cursor"] and (end-e["start"]<=DAY or any(e.get(a,{}).get("status")=="open" for a in ("direct","retest","twoCloses"))):
                bars=candles(venue,sym,end)
                base=median(b[4] for b in bars[:-1])
                if base<=0:
                    raise ValueError("zero turnover baseline")
                if bars[-1][4]>=1.5*base:
                    e.setdefault("volumeConfirmedAt",end)
                try:
                    q=book(venue,sym,e["unit"],end)
                    if q["observedAt"]>=end+BAR:
                        q=None
                except Exception:
                    q=None
                if not q:
                    e["missingBooks"]=e.get("missingBooks",0)+1
                if "volumeConfirmedAt" in e:
                    advance(e,bars,end,q,allow_entries=allow_entries)
                else:
                    e["cursor"]=end
            for a in ("direct","retest","twoCloses"):
                leg=e.get(a,{})
                if leg.get("status")=="closed" and "net" not in leg:
                    settle(venue,sym,leg)
        except Exception as exc:
            return sym,str(exc)[:140]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for error in pool.map(update,events):
            if error:
                errors[error[0]]=error[1]
    state.update(errors=errors, asOf=now())
    return state


def report(prior,end, *, allow_entries=True):
    binance_state = venue_scan("Binance", prior.get("Binance", {}), end, allow_entries=allow_entries)
    okx_state = venue_scan("OKX", prior.get("OKX", {}), end, binance_state.get("discoveries"), allow_entries=allow_entries)
    return {"Binance":binance_state, "OKX":okx_state}

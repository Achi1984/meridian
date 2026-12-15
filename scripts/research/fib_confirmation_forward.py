"""Prospective paired observations of the 15m OKX demo Fibonacci signal. Public GETs only."""
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from okx_demo_preflight import HOST, INSTRUMENT
from okx_fib_demo import FEE, SIZE, signal
from paper_dashboard_git import BRANCH, api, blob, commit_files

BAR = 900_000
WINDOW = 28 * 86_400_000
FILE = "fib-confirmation-forward.json"
STUDY = "fib-confirmation-15m-v1"
MAX_AGE = 10_000


def now_ms():
    return time.time_ns() // 1_000_000


def read_public(path, **params):
    url = f"https://{HOST}/api/v5/{path}?" + urlencode(params)
    req = Request(url, headers={"x-simulated-trading": "1", "User-Agent": "Meridian-paper/1"})
    with urlopen(req, timeout=15) as response:
        payload = json.load(response)
    if payload["code"] != "0":
        raise ValueError(f"{path}: {payload['code']}")
    return payload["data"]


def observe_market():
    contract, = read_public("public/instruments", instType="FUTURES", instId=INSTRUMENT)
    expected = {"instId": INSTRUMENT, "instType": "FUTURES", "state": "live", "settleCcy": "USD",
                "ctType": "linear", "ctValCcy": "BTC"}
    if (any(contract.get(k) != v for k,v in expected.items()) or
            tuple(D(contract[k]) for k in ("ctVal", "minSz", "lotSz")) != (D(1), SIZE, SIZE)):
        raise ValueError("unexpected Fib market")
    tick = D(contract["tickSz"])
    raw = read_public("market/candles", instId=INSTRUMENT, bar="15m", limit=100)
    bars = sorted((int(r[0]), *map(D, r[1:5])) for r in raw if r[8] == "1")
    observed = now_ms()
    if (len(bars) < 26 or not tick.is_finite() or tick <= 0
            or any(t % BAR or not 0 < lo <= min(o,c) <= max(o,c) <= hi for t,o,hi,lo,c in bars)
            or any(b[0]-a[0] != BAR for a,b in zip(bars,bars[1:]))
            or not 0 <= observed-bars[-1][0]-BAR < BAR):
        raise ValueError("incomplete or stale Fibonacci candles")
    for attempt in range(3):
        book, = read_public("market/books", instId=INSTRUMENT, sz=1)
        received = now_ms()
        stamp = int(book["ts"])
        if stamp >= observed or attempt == 2:
            break
        time.sleep(0.25)
    bid, ask = D(book["bids"][0][0]), D(book["asks"][0][0])
    lot = D(contract["ctVal"])
    sizes = [lot*D(book[side][0][1]) for side in ("bids","asks")]
    quote = None
    if (min(sizes) >= SIZE and 0 < bid <= ask
            and observed <= stamp <= received and received-stamp <= MAX_AGE
            and stamp >= bars[-1][0]+BAR and received < bars[-1][0]+2*BAR):
        quote = {"at": stamp, "received": received, "bid": str(bid), "ask": str(ask)}
    return bars, signal(bars,tick), quote, observed


def funding_schedule():
    try:
        row, = read_public("public/funding-rate", instId=INSTRUMENT)
        received = now_ms()
        stamp, upcoming, following = (int(row[k]) for k in ("ts","fundingTime","nextFundingTime"))
        if row["instId"]==INSTRUMENT and 0 <= received-stamp <= 300_000 and received < upcoming < following:
            return dict(instrument=INSTRUMENT, venueAt=stamp, receivedAt=received,
                        fundingTime=upcoming, nextFundingTime=following)
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        pass
    return None


def observe():
    # Keep the optional public funding lookup off the path to the executable quote.
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(funding_schedule)
        bars, setup, quote, observed = observe_market()
        if quote is not None and future.done():
            schedule = future.result()
            if (schedule and schedule["receivedAt"] <= quote["received"] and
                    schedule["venueAt"] <= quote["at"] < schedule["fundingTime"] and
                    quote["received"]-schedule["venueAt"] <= 300_000):
                quote["fundingSchedule"] = schedule
        return bars, setup, quote, observed


def new_report(observed):
    start = (observed//BAR+1)*BAR
    return dict(study=STUDY, instrument=INSTRUMENT, currency="USD", start=start,
                end=start+WINDOW, asOf=observed, lastClose=None, missedBars=0,
                status="collecting", ordersPlaced=False, candidates=[], rules={
                    "barMs": BAR, "sizeBTC": str(SIZE), "feeRatePerSide": str(FEE),
                    "exit": "First sampled executable quote following a completed-bar stop/2R target trigger or four-bar deadline. Unknown partial-entry-bar touches unresolved.",
                    "funding": "excluded; totals before funding; no profitability verdict",
                    "minimumCandidates": 50, "minimumConfirmedEntries": 20,
                    "priceBasis": "public demo-market top of book in USD; modeled full-size executions, distinct from account-specific USDC receipts",
                })


def pending():
    return {"state":"waiting"}


def unresolved(arm, reason):
    arm.update(state="unresolved", reason=reason)


def enter(arm, c, quote):
    if quote is None:
        unresolved(arm,"entry_quote_unavailable")
        return
    sign = 1 if c["side"] == "buy" else -1
    entry = D(quote["ask" if sign == 1 else "bid"])
    risk = (entry-D(c["stop"]))*sign
    if risk <= 0:
        unresolved(arm,"entry_beyond_stop")
        return
    arm.update(state="open", entry=str(entry), entryQuote=quote,
               target=str(entry+sign*2*risk))


def update_arm(arm, c, bars, quote):
    if arm["state"] != "open":
        return
    entry_at = arm["entryQuote"]["at"]
    long = c["side"] == "buy"
    stop, target = D(c["stop"]), D(arm["target"])
    deadline = c["deadline"]
    if bars[0][0] > entry_at:
        unresolved(arm,"missing_exit_bars")
        return
    for t, _, high, low, _ in bars:
        close = t+BAR
        if close <= entry_at or close > deadline:
            continue
        hit_stop = low <= stop if long else high >= stop
        hit_target = high >= target if long else low <= target
        if not (hit_stop or hit_target or close == deadline):
            continue
        if t < entry_at and (hit_stop or hit_target):
            unresolved(arm,"partial_entry_bar_touch")
            return
        if close != bars[-1][0]+BAR or quote is None:
            unresolved(arm,"exit_quote_unavailable")
            return
        # Both models exit at the sampled quote regardless of intrabar touch order.
        reason = "stop_and_target" if hit_stop and hit_target else "stop" if hit_stop else "target" if hit_target else "deadline"
        exit_price = D(quote["bid" if long else "ask"])
        entry = D(arm["entry"])
        fee = SIZE*(entry+exit_price)*FEE
        net = (1 if long else -1)*SIZE*(exit_price-entry)-fee
        arm.update(state="closed", reason=reason, exit=str(exit_price), exitQuote=quote,
                   triggerBarClose=close, feesUSD=str(fee), netUSD=str(net))
        return
    if bars[-1][0]+BAR > deadline:
        unresolved(arm,"missing_exit_bars")


def summarize(items):
    paired = [c for c in items if c["immediate"]["state"]=="closed"
              and c["confirmed"]["state"] in ("closed","skipped")]
    bad = sum(any(c[k]["state"]=="unresolved" for k in ("immediate","confirmed")) for c in items)
    a = sum((D(c["immediate"]["netUSD"]) for c in paired),D(0))
    b = sum((D(c["confirmed"].get("netUSD","0")) for c in paired),D(0))
    return dict(candidates=len(items), confirmed=sum("entryQuote" in c["confirmed"] for c in items),
                skipped=sum(c["confirmed"]["state"]=="skipped" for c in items),
                unresolved=bad, paired=len(paired), immediateNetUSD=float(a) if paired else None,
                confirmedNetUSD=float(b) if paired else None, differenceUSD=float(b-a) if paired else None)


def advance(report, bars, setup, quote, observed, *, allow_entries=True):
    close = bars[-1][0]+BAR
    if report["study"] != STUDY:
        raise ValueError("unexpected report")
    if report["status"]=="complete" or close < report["start"]:
        report["summary"] = summarize(report["candidates"])
        return
    last = report["lastClose"]
    if last is not None and close <= last:
        return
    start, end = report["start"], report["end"]
    expected = last+BAR if last is not None else start
    report["missedBars"] += max(0,(min(close,end)-expected)//BAR)
    for c in report["candidates"]:
        b = c["confirmed"]
        if b["state"]=="waiting":
            if not allow_entries:
                unresolved(b,"archived_before_confirmation")
            elif close != c["signalClose"]+BAR:
                unresolved(b,"missed_confirmation")
            else:
                level = D(c["signalHigh"] if c["side"]=="buy" else c["signalLow"])
                passed = bars[-1][4] > level if c["side"]=="buy" else bars[-1][4] < level
                if passed:
                    enter(b,c,quote)
                else:
                    b.update(state="skipped",reason="no_confirmation")
        for key in ("immediate","confirmed"):
            update_arm(c[key],c,bars,quote)
    if allow_entries and setup and start <= close <= end-4*BAR:
        c = dict(signalClose=close, observedAt=observed, side=setup["side"], stop=setup["stop"],
                 signalHigh=str(bars[-1][2]), signalLow=str(bars[-1][3]), deadline=close+4*BAR,
                 immediate=pending(), confirmed=pending())
        enter(c["immediate"],c,quote)
        report["candidates"].append(c)
    report.update(lastClose=close, asOf=observed, status="complete" if close>=end else "collecting",
                  summary=summarize(report["candidates"]))


def run():
    repo = os.environ["GITHUB_REPOSITORY"]
    observation = None
    for attempt in range(5):
        head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
        files = api(f"repos/{repo}/git/trees/{head}")["tree"]
        sha = next((f["sha"] for f in files if f["path"]==FILE),None)
        prior = blob(repo,sha) if sha else b""
        if not prior:
            return
        report = json.loads(prior)
        if not any(c[k]["state"] in ("waiting", "open") for c in report["candidates"]
                   for k in ("immediate", "confirmed")):
            return
        if observation is None:
            observation = observe()
        advance(report, *observation, allow_entries=False)
        data = (json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode()
        if data==prior:
            return
        try:
            commit_files(repo,head,{FILE:data},"Observe prospective Fib confirmation paper pairs")
            return
        except subprocess.CalledProcessError:
            if attempt==4:
                raise
            time.sleep(2**attempt)


if __name__=="__main__":
    run()

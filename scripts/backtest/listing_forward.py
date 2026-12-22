"""P2 Listing-Short – forward paper test of the unchanged pre-registered rule (issue #2105, 18.12.2026).

Paper only: no exchange account, no orders. Public data from data.binance.vision.
Trading rule as in listing_short.py, main variant. Unlike the day-level backtest,
the forward ledger excludes payments after the stop and flags uncertain funding.
- A new Binance USDT-M perp is detected when its first daily kline file appears (listing day = day 0).
- Entry short at the open of day 2. Fixed stop 40 % above entry (intrabar, exit at max(open, stop)).
- Exit at the close of day 31 (30 trading days). Risk 0.6 % of the account to the stop = 1.5 % notional.
- Costs 1/10/1 bps per side; funding from the monthly archive once it is published.
- Stops: validate minute bars up to the first hit. Funding in that minute is ambiguous and stays pending.
Usage: listing_forward.py STATE.json  (reads the previous state if the file exists, writes it back)
Decision together with MT on 16.06.2027.
"""
import csv
import datetime as dt
import io
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
import zipfile
import zlib

COST = 2 * (1 + 10 + 1) / 1e4
STOP, ENTRY_DAY, HOLD, FRAC = 0.40, 2, 30, 0.006 / 0.40
EXIT_DAY = ENTRY_DAY + HOLD - 1
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DAILY = "data/futures/um/daily/klines/"
STABLE = {"USDCUSDT", "FDUSDUSDT", "TUSDUSDT", "BUSDUSDT", "USDPUSDT", "DAIUSDT", "EURUSDT", "USDEUSDT"}
FR = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{y}-{m:02d}.zip"
KL = "https://data.binance.vision/" + DAILY + "{s}/1d/{s}-1d-{d}.zip"
MINUTES = "https://data.binance.vision/" + DAILY + "{s}/1m/{s}-1m-{d}.zip"
DAY = 86400000
MINUTE = 60000
STOP_FUNDING_RULE = "first-hit-minute-v2"


def s3_list(prefix, delimiter="/"):
    keys, prefixes, marker = [], [], ""
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "delimiter": delimiter, "marker": marker})
        with urllib.request.urlopen(f"{S3}?{q}", timeout=60) as r:
            xml = r.read().decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
        prefixes += re.findall(r"<Prefix>([^<]+)</Prefix>", xml)[1:]
        if "<IsTruncated>true</IsTruncated>" not in xml:
            return keys, prefixes
        nxt = re.findall(r"<NextMarker>([^<]+)</NextMarker>", xml)
        marker = nxt[0] if nxt else (keys or prefixes)[-1]


def zip_rows(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
    except Exception:
        return []
    out = []
    for name in z.namelist():
        out += [row for row in csv.reader(io.TextIOWrapper(z.open(name))) if row and row[0].isdigit()]
    return out


def ms(t):
    t = int(t)
    return t // 1000 if t > 10**14 else t


def daily_dates(sym):
    keys, _ = s3_list(f"{DAILY}{sym}/1d/", delimiter="")
    return sorted(set(re.findall(r"-1d-(\d{4}-\d{2}-\d{2})\.zip", "\n".join(keys))))


def bars_for(sym, dates):
    bars = []
    for d in dates:
        for r in zip_rows(KL.format(s=sym, d=d)):
            bars.append((ms(r[0]), *(float(x) for x in r[1:5])))
    return sorted(set(bars))


def first_stop_minute(sym, day, stop, exit_price):
    """Return a lower bound for the stop time only with an unbroken minute prefix."""
    rows = zip_rows(MINUTES.format(s=sym, d=day_str(day)))
    if not rows or len(rows) > DAY // MINUTE:
        return None
    stamps = [ms(r[0]) for r in rows]
    if len(set(stamps)) != len(stamps):
        return None
    for i, row in enumerate(rows):
        if stamps[i] != day + i * MINUTE:
            return None
        o, high, low, close = map(float, row[1:5])
        if not (0 < low <= o <= high and low <= close <= high and math.isfinite(high)):
            return None
        if high >= stop:
            # The daily simulator fills at max(day open, stop), even on intraday gaps.
            expected = max(float(rows[0][1]), stop)
            return stamps[i] if math.isclose(exit_price, expected, rel_tol=1e-12) else None
    return None


def funding(sym, start_ms, end_ms, *, stop=None, exit_price=None):
    """Calendar-day close or first stop minute. Never guess event ordering within a minute."""
    events = {}
    intervals = {}
    y, m = dt.datetime.fromtimestamp(start_ms / 1000, dt.timezone.utc).timetuple()[:2]
    end = dt.datetime.fromtimestamp(end_ms / 1000, dt.timezone.utc)
    while (y, m) <= (end.year, end.month):
        rows = zip_rows(FR.format(s=sym, y=y, m=m))
        if not rows:
            return None
        for row in rows:
            stamp = ms(row[0])
            if start_ms <= stamp < end_ms + DAY:
                # Normalize sub-minute publication jitter on the UTC grid.
                if stamp % 3600000 >= MINUTE:
                    return None
                stamp -= stamp % MINUTE
                rate = float(row[2])
                if stamp in events or not math.isfinite(rate):
                    return None
                interval = float(row[1]) * 3600000
                if not 0 < interval <= DAY or interval % 3600000:
                    return None
                intervals[stamp] = interval
                events[stamp] = rate
        m += 1
        if m == 13:
            y, m = y + 1, 1
    if not events:
        return None
    cutoff = end_ms + DAY
    if stop is not None:
        cutoff = first_stop_minute(sym, end_ms, stop, exit_price)
        if cutoff is None or any(cutoff <= stamp < cutoff + MINUTE for stamp in events):
            return None
    # Entry at UTC midnight includes its settlement. A stop needs evidence
    # through its entire minute, even when the expected row is absent.
    stamps = sorted(events)
    limit = cutoff if stop is None else cutoff + MINUTE
    if stamps[0] != start_ms:
        return None
    for a, b in zip(stamps, stamps[1:]):
        if a >= cutoff:
            break
        expected = a + min(intervals[a], intervals[b])
        if expected < b and expected < limit:
            return None
    if stamps[-1] + intervals[stamps[-1]] < limit:
        return None
    return sum(rate for stamp, rate in events.items() if stamp < cutoff)



def update_trade(t, today_ms):
    # Earlier versions included every payment on a stop day. Reprice those cached exits.
    if (t.get("status") in ("closed", "stopped") and t.get("fundingRule") == STOP_FUNDING_RULE
            and t.get("fundingFinal") and t.get("gapDays") == []):
        return t
    if (t.get("status") in ("closed", "stopped") and t.get("gapDays") == []
            and all(k in t for k in ("entryDate", "lastDate", "move", "day"))
            and ENTRY_DAY <= t["day"] <= EXIT_DAY):
        # A temporary archive outage cannot undo an observed exit.
        def midnight(date):
            return int(dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
        return settle(t, midnight(t["entryDate"]), midnight(t["lastDate"]))
    # Rebuild from source. Never carry an old price or profit through a failed refresh.
    identity = {key: t[key] for key in ("symbol", "listed")}
    t.clear()
    t.update(identity, status="invalid", fundingFinal=False)
    listed_ms = int(dt.datetime.strptime(t["listed"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    dates = [d for d in daily_dates(t["symbol"]) if d >= t["listed"]][:EXIT_DAY + 10]
    # Bars by calendar day offset from the listing day, so a missing daily file cannot shift day 2 or day 31.
    by_day = {}
    for b in bars_for(t["symbol"], dates):
        off = (b[0] - listed_ms) // DAY
        if 0 <= off:
            by_day[off] = b
    if ENTRY_DAY not in by_day:
        t["status"] = "waiting" if not by_day or max(by_day) < ENTRY_DAY else "invalid"  # no day-2 bar: not tradable
        return t
    e = by_day[ENTRY_DAY][1]
    stop = e * (1 + STOP)
    t.update(entryDate=day_str(by_day[ENTRY_DAY][0]), entry=e, stop=round(stop, 10))
    days = sorted(d for d in by_day if d >= ENTRY_DAY)
    t["gapDays"] = [d for d in range(ENTRY_DAY, min(max(days), EXIT_DAY) + 1) if d not in by_day]
    status, last = "open", days[-1]
    px = by_day[last][4]
    for d in range(ENTRY_DAY, min(last, EXIT_DAY) + 1):
        if d not in by_day:
            t["error"] = "Missing daily bar before exit; retry pending"
            return t
        _, o, h, _, c = by_day[d]
        if h >= stop:
            t["gapDays"] = []  # missing bars after an observed stop are irrelevant
            status, px, last = "stopped", max(o, stop), d
            break
        if d == EXIT_DAY:
            status, px, last = "closed", c, d
            break
    if status == "open" and today_ms - by_day[last][0] > 5 * DAY:
        t["error"] = "Stale archive; delisting unconfirmed"
        return t
    t.update(status=status, lastDate=day_str(by_day[last][0]), price=px, day=last, move=round(-(px / e - 1), 6))
    return settle(t, by_day[ENTRY_DAY][0], by_day[last][0])


def settle(t, start_ms, end_ms):
    status = t["status"]
    fund = None
    t.pop("error", None)
    if status != "open":
        try:
            options = {}
            t["fundingRule"] = STOP_FUNDING_RULE
            if status == "stopped":
                options = {"stop": t["entry"] * (1 + STOP), "exit_price": t["price"]}
            fund = funding(t["symbol"], start_ms, end_ms, **options)
        except (ValueError, KeyError, IndexError, TypeError, OSError, zipfile.BadZipFile,
                zlib.error, csv.Error, EOFError, OverflowError) as exc:
            # Preserve the exit, but clear any cached unverified funding and recompute net.
            t["error"] = str(exc)[:200]
    t["fundingFinal"] = fund is not None
    t["fundingPctNotional"] = round(100 * fund, 4) if fund is not None else None  # short receives positive funding
    # % of the account: price move and costs on 1.5 % notional (open trades carry only the entry side),
    # funding on the same notional once the monthly archive is published (until then 0, marked provisional).
    net = t["move"] * FRAC - FRAC * (COST if status != "open" else COST / 2) + (fund or 0.0) * FRAC
    t["netPctAccount"] = round(100 * net, 4)
    return t


def day_str(t_ms):
    return dt.datetime.fromtimestamp(t_ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d")


def summarize(trades):
    done = [t for t in trades if t.get("status") in ("closed", "stopped", "delisted")]
    gp = sum(t["netPctAccount"] for t in done if t["netPctAccount"] > 0)
    gl = -sum(t["netPctAccount"] for t in done if t["netPctAccount"] < 0)
    open_ = [t for t in trades if t.get("status") == "open"]
    return {"listings": len(trades), "closed": len(done), "open": len(open_),
            "waiting": sum(t.get("status") == "waiting" for t in trades),
            "stopped": sum(t.get("status") == "stopped" for t in done),
            "realizedPctAccount": round(gp - gl, 4), "pf": round(gp / gl, 2) if gl else None,
            "openPctAccount": round(sum(t.get("netPctAccount") or 0 for t in open_), 4),
            "winRate": round(100 * sum(t["netPctAccount"] > 0 for t in done) / len(done), 1) if done else None,
            "fundingPending": sum(not t.get("fundingFinal") for t in done),
            "invalid": sum(t.get("status") == "invalid" for t in trades)}


def main(path):
    now = dt.datetime.now(dt.timezone.utc)
    today_ms = int(now.timestamp() * 1000)
    state = {}
    if os.path.exists(path):
        with open(path) as f:
            state = json.load(f)
    _, prefixes = s3_list(DAILY)
    syms = sorted(s for s in (p[len(DAILY):].strip("/") for p in prefixes)
                  if s.endswith("USDT") and "_" not in s and s not in STABLE)
    if not state.get("seen"):  # first run: everything listed so far is history, not part of the test
        state = {"id": "MERIDIAN-LISTING-SHORT-FORWARD", "start": now.strftime("%Y-%m-%d"), "seen": syms, "trades": []}
    seen = set(state["seen"])
    for s in syms:
        if s in seen:
            continue
        dates = daily_dates(s)
        if not dates:
            continue  # prefix may appear before the first daily archive
        seen.add(s)
        if dates[0] >= state["start"]:
            state["trades"].append({"symbol": s, "listed": dates[0], "status": "waiting"})
    state["seen"] = sorted(seen)
    for t in state["trades"]:
        try:
            update_trade(t, today_ms)
        except Exception as e:  # one broken symbol must not stop the tracker
            t.update(status="invalid", fundingFinal=False, error=str(e)[:200])
    state.update(asOf=now.strftime("%Y-%m-%dT%H:%M:%SZ"), rule="Short Tag 2 nach Listing, Stop +40 %, Ausstieg nach 30 Tagen, 1,5 % Notional",
                 decisionDate="2027-06-16", summary=summarize(state["trades"]))
    with open(path, "w") as f:
        json.dump(state, f, indent=1)
    s = state["summary"]
    with open("summary.md", "a") as f:
        f.write(f"\n### P2 Listing-Short Forward\nseit {state['start']} · {s['listings']} Listings · {s['closed']} abgeschlossen "
                f"({s['stopped']} ausgestoppt) · {s['open']} offen · {s['invalid']} ungeklärt · realisiert {s['realizedPctAccount']} % Konto · Funding offen: {s['fundingPending']}\n")
    print(json.dumps(s))


if __name__ == "__main__":
    main(sys.argv[1])

"""ME1: month-end flow paper bot (TLT month-end + 60/40 rebalancing lead). Paper only, no orders.

Rules are frozen in research/MONTH-END-FLOW-V1-PREREGISTRATION.md. Standard library only.
Every run (1) stores the target for the next session before its outcome is known and
(2) books past sessions from the STORED targets, never from recomputed ones.
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from decimal import Decimal
from zoneinfo import ZoneInfo

ID = "MERIDIAN-ME1-MONTH-END-FLOW"
NY = ZoneInfo("America/New_York")
SYMBOLS = ("SPY", "IEF", "TLT")
WARMUP = dt.date(2002, 7, 31)        # fixed: the threshold signal is path dependent
TECH_START = "2027-01-04"            # first stored decision, technical run, never scored
SCORE_START = "2027-02-01"           # first close at which a scored position may be opened
HISTORY_SESSIONS = 5895              # common sessions 2002-07-30 .. 2025-12-31
# Sorted ISO session dates joined with LF, no trailing LF. Reproduced independently in tests.
HISTORY_DATES = "bbb87832e95c84f64fe138992c06920d8a3c6c9d85d12d4541f058a8554c5754"
BANDS = [i / 1000 for i in range(26)]  # 0 .. 2.5 %
SCALE = 0.015
COST_REB = 0.0001                    # per unit of turnover and leg
COST_TLT = 0.0002                    # per side
CASH = 0.04                          # p.a., charged while TLT is held
ABORT_DD = -0.15                     # combined book A, daily closes
# Full-day NYSE closures. A year that is not listed stops the bot instead of guessing.
HOLIDAYS = {
    2026: "01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25",
    2027: "01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24",
    2028: "01-17 02-21 04-14 05-29 06-19 07-04 09-04 11-23 12-25",
    2029: "01-01 01-15 02-19 03-30 05-28 06-19 07-04 09-03 11-22 12-25",
}


def is_session(day):
    if day.year not in HOLIDAYS:
        raise SystemExit(f"no NYSE calendar for {day.year}")
    return day.weekday() < 5 and day.strftime("%m-%d") not in HOLIDAYS[day.year].split()


def next_session(day):
    day += dt.timedelta(days=1)
    while not is_session(day):
        day += dt.timedelta(days=1)
    return day


def sessions_left(day):
    """Sessions after `day` in the same month."""
    n, d = 0, day + dt.timedelta(days=1)
    while d.month == day.month:
        n += is_session(d)
        d += dt.timedelta(days=1)
    return n


def sign(x):
    return (x > 0) - (x < 0)


def fetch(symbol, now):
    p1 = int(dt.datetime(2002, 7, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={p1}"
           f"&period2={int(now.timestamp())}&interval=1d&events=div%2Csplit")
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return parse(json.load(r), now, symbol)
        except (OSError, ValueError, IndexError, KeyError, TypeError) as e:
            if attempt == 4:
                raise SystemExit(f"no data for {symbol}: {e}")
            time.sleep(4 * 2 ** attempt)


def parse(raw, now, symbol=None):
    """{date: (open, close, adjusted close)} of finished sessions only."""
    chart = raw["chart"]
    if chart.get("error") or not chart.get("result") or len(chart["result"]) != 1:
        raise ValueError("invalid chart response")
    res = chart["result"][0]
    if symbol and res.get("meta", {}).get("symbol") != symbol:
        raise ValueError(f"unexpected symbol, expected {symbol}")
    q, adj = res["indicators"]["quote"][0], res["indicators"]["adjclose"][0]["adjclose"]
    local, out, prev = now.astimezone(NY), {}, None
    for t, o, c, a in zip(res["timestamp"], q["open"], q["close"], adj, strict=True):
        if type(t) is not int:
            raise ValueError("invalid timestamp")
        day = dt.datetime.fromtimestamp(t, NY).date()
        if day > local.date() or (prev and day <= prev):
            raise ValueError(f"future, duplicate or unordered session {day}")
        prev = day
        if day == local.date() and local.time() < dt.time(16, 20):
            continue
        if day < WARMUP - dt.timedelta(days=1):
            continue
        if day.year >= 2026 and not is_session(day):
            raise ValueError(f"unexpected session {day}")
        if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in (o, c, a)):
            raise ValueError(f"invalid price on {day}")
        out[day] = (o, c, a)
    return out


def check_history(px):
    """The signals are path dependent, so a truncated or holed history must stop the run."""
    for s in SYMBOLS:
        days = sorted(d.isoformat() for d in px[s] if dt.date(2002, 7, 30) <= d < dt.date(2026, 1, 1))
        digest = hashlib.sha256("\n".join(days).encode()).hexdigest()
        if len(days) != HISTORY_SESSIONS or digest != HISTORY_DATES or dt.date(2026, 1, 2) not in px[s]:
            raise SystemExit(f"invalid session dates for {s}: {len(days)} before 2026, expected {HISTORY_SESSIONS}")


def build(px):
    """Aligned daily rows with total returns, the open split and both signals."""
    days = sorted(set.intersection(*(set(px[s]) for s in SYMBOLS)))
    recent = [d for d in days if d.year in HOLIDAYS]
    if recent:
        want, d = [], dt.date(2026, 1, 2)
        while d <= recent[-1]:
            want.append(d)
            if d == recent[-1]:
                break
            d = next_session(d)
        if want != recent:
            raise SystemExit(f"session gap: {sorted(set(want) ^ set(recent))[:5]}")
    rows, w, cal = [], [0.6] * len(BANDS), 0.6
    for prev, day in zip(days, days[1:]):
        r = {}
        for s in SYMBOLS:
            o, c, a = px[s][day]
            total = a / px[s][prev][2] - 1
            r[s] = total
            r[s + "_id"] = c / o - 1
            r[s + "_on"] = (1 + total) / (c / o) - 1
        if day < WARMUP:
            continue
        ds, di, off = r["SPY"], r["IEF"], []
        for i, band in enumerate(BANDS):
            w[i] = w[i] * (1 + ds) / (w[i] * (1 + ds) + (1 - w[i]) * (1 + di))
            off.append(w[i] - 0.6)
            if abs(off[-1]) >= band:
                w[i] = 0.6
        if day.month != prev.month:
            cal = 0.6
        cal = cal * (1 + ds) / (cal * (1 + ds) + (1 - cal) * (1 + di))
        rows.append(dict(r, day=day, th=sum(off) / len(off), ca=cal - 0.6))
    return rows


def target(rows, i, nxt, left):
    """Weights for session `nxt`, decided with rows up to and including i.
    `left` = sessions remaining in the month after nxt."""
    part = max(-1.0, min(1.0, -rows[i]["th"] / SCALE))
    cal = 0.0
    if left < 5:
        cal = -sign(rows[i]["ca"])
    if nxt.month != rows[i]["day"].month and i >= 4:
        cal = sign(rows[i - 4]["ca"])
    return {"reb": (part + cal) / 2, "tlt": 1 if left < 5 else 0}


def book(rows, targets, start):
    """Daily results. `targets` maps a session to its stored weights.
    A: switch at the deciding close. B: rebalancing leg one open later (TLT is known by calendar)."""
    out, prev, exited = [], {"reb": 0.0, "tlt": 0}, False
    for r in rows:
        if r["day"].isoformat() <= start:
            continue
        cur = targets.get(r["day"].isoformat())
        if cur is None:  # a missing decision means flat, never a reconstructed position
            cur = {"reb": 0.0, "tlt": 0}
        turn = 2 * COST_REB * abs(cur["reb"] - prev["reb"])
        a = cur["reb"] * (r["SPY"] - r["IEF"]) - turn
        b = (prev["reb"] * (r["SPY_on"] - r["IEF_on"]) + cur["reb"] * (r["SPY_id"] - r["IEF_id"]) - turn)
        t = cur["tlt"] * (r["TLT"] - CASH / 252)
        if cur["tlt"] and not prev["tlt"]:
            t -= COST_TLT
        if prev["tlt"] and not cur["tlt"] and not exited:  # early exit (abort or missed run)
            t -= COST_TLT
        # the regular exit is booked on the last held session of the month
        exited = bool(cur["tlt"] and targets.get("exit:" + r["day"].isoformat()))
        if exited:
            t -= COST_TLT
        out.append({"day": r["day"].isoformat(), "rebA": a, "rebB": b, "tlt": t})
        prev = cur
    return out


def freeze(state, part, res):
    """A booked day is final. Later price revisions are reported, never applied."""
    ledger = state["booked"][part]
    for r in res:
        new = {k: round(r[k], 8) for k in ("rebA", "rebB", "tlt")}
        old = ledger.setdefault(r["day"], new)
        if any(abs(old[k] - new[k]) > 1e-5 for k in new):
            note = {"booked": r["day"], "part": part, "stored": old, "recomputed": new}
            if note not in state["revisions"]:
                state["revisions"].append(note)
    return [dict(v, day=k) for k, v in sorted(ledger.items())]


def stats(res):
    out = {}
    for key, cols in (("A", ("rebA", "tlt")), ("B", ("rebB", "tlt")), ("rebA", ("rebA",)),
                      ("rebB", ("rebB",)), ("tlt", ("tlt",))):
        eq = peak = 1.0
        dd = 0.0
        for r in res:
            eq *= 1 + sum(r[c] for c in cols)
            peak = max(peak, eq)
            dd = min(dd, eq / peak - 1)
        out[key] = {"returnPct": round(100 * (eq - 1), 3), "maxDrawdownPct": round(100 * dd, 3)}
    return out


def first_breach(scored):
    """First 15% drawdown of A on the immutable daily ledger, before display rounding."""
    eq = peak = Decimal(1)
    remaining = 1 + Decimal(str(ABORT_DD))
    for r in scored:
        eq *= 1 + Decimal(str(r["rebA"])) + Decimal(str(r["tlt"]))
        peak = max(peak, eq)
        if eq <= peak * remaining:
            return r["day"]
    return None


def check_state(state, known, expected):
    """A missing prior booking must never be reconstructed from revised prices."""
    if state.get("id") != ID or state.get("mode") != "paper" or state.get("orders") != 0:
        raise SystemExit("invalid ME1 paper state")
    prior = state["lastSession"]
    if prior > expected.isoformat():
        raise SystemExit("stored state is newer than available prices")
    old = {k for k in known if k <= prior}
    for part in ("technical", "scored"):
        ledger = state["booked"][part]
        if set(ledger) != {k for k in old if (k <= SCORE_START) == (part == "technical")}:
            raise SystemExit(f"inconsistent {part} ledger")
        for r in ledger.values():
            if any(type(r[c]) not in (int, float) or not math.isfinite(r[c]) for c in ("rebA", "rebB", "tlt")):
                raise SystemExit(f"invalid {part} result")
    decisions, missed = state["decisions"], set(state["missed"])
    if set(decisions) & missed or not old <= (set(decisions) | missed):
        raise SystemExit("inconsistent decision log")
    for key, v in decisions.items():
        day, signal = dt.date.fromisoformat(key), dt.date.fromisoformat(v["signalDay"])
        at = dt.datetime.fromisoformat(v["decidedAt"])
        if (v["signalDay"] < TECH_START or v["signalDay"] > prior or not is_session(signal)
                or next_session(signal) != day or not -1 <= v["reb"] <= 1 or v["tlt"] not in (0, 1)
                or not dt.datetime.combine(signal, dt.time(16, 20), NY) <= at < dt.datetime.combine(day, dt.time(9, 30), NY)):
            raise SystemExit(f"invalid stored decision for {key}")


def decide(state, rows, now):
    """Store the target for the next session once. Existing entries are never changed."""
    i, log = len(rows) - 1, state["decisions"]
    last = rows[i]["day"]
    if last.isoformat() < TECH_START:
        return None
    nxt = next_session(last)
    left = sessions_left(nxt)
    key = nxt.isoformat()
    t = {"reb": 0.0, "tlt": 0} if state["abortedAt"] else target(rows, i, nxt, left)
    if key in log:
        if abs(log[key]["reb"] - t["reb"]) > 0.005 or log[key]["tlt"] != t["tlt"]:
            note = {"session": key, "stored": log[key]["reb"], "recomputed": round(t["reb"], 6)}
            if note not in state["revisions"]:
                state["revisions"].append(note)
        return key
    if key in state["missed"] or now >= dt.datetime.combine(nxt, dt.time(9, 30), NY):
        state["missed"] = sorted(set(state["missed"]) | {key})
        return None
    log[key] = {"reb": round(t["reb"], 6), "tlt": t["tlt"], "exit": left == 0, "signalDay": last.isoformat(),
                "threshold": round(rows[i]["th"], 6), "calendar": round(rows[i]["ca"], 6),
                "decidedAt": now.astimezone(dt.timezone.utc).isoformat(timespec="seconds")}
    return key


def run(state, px, now):
    rows = build(px)
    if not rows:
        raise SystemExit("no finished sessions")
    # stale prices must not silently turn into an old decision
    expected = now.astimezone(NY).date()
    if not is_session(expected) or now.astimezone(NY).time() < dt.time(16, 20):
        expected -= dt.timedelta(days=1)
        while not is_session(expected):
            expected -= dt.timedelta(days=1)
    if rows[-1]["day"] != expected:
        raise SystemExit(f"last finished session {rows[-1]['day']}, expected {expected}")
    known = [r["day"].isoformat() for r in rows if r["day"].isoformat() > TECH_START]
    if state is None:
        state = {"id": ID, "decisions": {}, "revisions": [], "missed": [], "abortedAt": None,
                 "booked": {"technical": {}, "scored": {}}}
    else:
        check_state(state, known, expected)
    state["missed"] = sorted(set(state["missed"]) | {k for k in known if k not in state["decisions"]})
    targets = {}
    for k, v in state["decisions"].items():
        targets[k] = v
        if v["exit"]:
            targets["exit:" + k] = True
    tech = freeze(state, "technical", book([r for r in rows if r["day"].isoformat() <= SCORE_START], targets, TECH_START))
    scored = freeze(state, "scored", book(rows, targets, SCORE_START))
    s = stats(scored)
    # the stop is checked before a new target is issued and is final for this version
    if not state["abortedAt"]:
        state["abortedAt"] = first_breach(scored)
    key = decide(state, rows, now)
    state.update(asOf=now.astimezone(dt.timezone.utc).isoformat(timespec="seconds"), mode="paper", orders=0,
                 lastSession=rows[-1]["day"].isoformat(), next=dict(state["decisions"][key], session=key) if key else None,
                 technicalRun={"from": TECH_START, "to": SCORE_START, "scored": False, "days": len(tech), "stats": stats(tech)},
                 scored={"from": SCORE_START, "days": len(scored), "stats": s})
    return state


def summary(st):
    n, s = st["next"], st["scored"]["stats"]
    lines = [f"### Monatsende-Bot ME1 (Paper) · {st['lastSession']}", ""]
    if n:
        lines += [f"Ziel für {n['session']}: SPY {n['reb']:+.1%}, IEF {-n['reb']:+.1%}, TLT {100 * n['tlt']} %", ""]
    else:
        lines += ["Noch keine Entscheidung (Start 04.01.2027) oder Termin verpasst.", ""]
    lines += [f"Gewertet ab {SCORE_START}: {st['scored']['days']} Tage", "", "| Buch | Ergebnis | Rückgang |", "|---|---|---|"]
    lines += [f"| {k} | {v['returnPct']} % | {v['maxDrawdownPct']} % |" for k, v in s.items()]
    lines += ["", f"Verpasst: {len(st['missed'])} · Datenrevisionen: {len(st['revisions'])} · Abbruch: {st['abortedAt'] or 'nein'}", ""]
    return "\n".join(lines)


def main(path):
    now = dt.datetime.now(dt.timezone.utc)
    state = None
    if os.path.exists(path):
        with open(path) as f:
            state = json.load(f)
        if not isinstance(state, dict):
            raise SystemExit("invalid saved state")
    px = {s: fetch(s, now) for s in SYMBOLS}
    check_history(px)
    state = run(state, px, dt.datetime.now(dt.timezone.utc))
    with open(path + ".tmp", "w") as f:
        json.dump(state, f, indent=1, allow_nan=False)
    os.replace(path + ".tmp", path)
    print(summary(state))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "meridian-forward-month-end.json")

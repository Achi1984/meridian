"""Read-only size check for the cubrik demo account. No network, no orders.

Inputs are the saved results of four read-only cubrik tools. Prints JSON:
{"alarms": [...], "notes": [...], "checked": n}. Anything unreadable is an alarm.
"""
import argparse
import datetime as dt
import json
import math

ABS_CAP = 40000.0            # USD, #2250
BALANCE_SHARE = 0.40         # of the balance, #2250
RULE_START = "2026-12-23T20:53:34Z"  # M13.01 confirmed in #2250
DRIFT = 1.02                 # balance is read now, not at entry
D2_MARKETS = {c + "/USDT" for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX")}
D2_RISK = 0.006              # of the balance, entry to stop
D2_TOLERANCE = 1.10          # stop is set from the signal close, not the fill


def num(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} fehlt")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} ungültig")
    return float(value)


def when(text):
    t = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Zeitzone fehlt")
    return t


def usd(x):
    return f"{x:,.0f}".replace(",", ".")


def day(t):
    return t.strftime("%d.%m.")


def rows(data, key):
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        data = data["data"]
    if not isinstance(data, dict) or not isinstance(data.get(key), list):
        raise ValueError(f"{key} fehlt")
    return data[key]


def symbol(r):
    if not isinstance(r.get("symbol"), str) or not r["symbol"]:
        raise ValueError("Symbol fehlt")
    return r["symbol"]


def gold_entries(opened, closed):
    """Original size per entry: open rest plus all partial closes."""
    found = {}
    for items, is_open in ((opened, True), (closed, False)):
        for r in items:
            if symbol(r) != "XAU/USD":
                continue
            start = when(r["openedAt"])
            e = found.setdefault((start, r["side"]),
                                 {"start": start, "end": start, "notional": 0.0, "open": False})
            e["notional"] += num(r.get("quantity"), "Menge") * num(r.get("entryPrice"), "Einstieg")
            if is_open:
                e["open"] = True
            else:
                e["end"] = max(e["end"], when(r["closedAt"]))
    return list(found.values())


def check(cfd_open, cfd_closed, fut_open, balance, now):
    alarms, notes = [], []
    if isinstance(balance, dict) and isinstance(balance.get("data"), dict):
        balance = balance["data"]
    b = num(balance.get("balance"), "Kontostand")
    cap = min(ABS_CAP, BALANCE_SHARE * b * DRIFT)
    opened, closed = rows(cfd_open, "positions"), rows(cfd_closed, "trades")
    page = cfd_closed.get("data", cfd_closed)
    if page.get("nextCursor"):
        raise ValueError("CFD-Historie unvollständig")
    checked = 0

    entries = sorted(gold_entries(opened, closed), key=lambda e: e["start"])
    for e in entries:
        if not e["open"] and now - e["end"] > dt.timedelta(hours=26):
            continue
        checked += 1
        new = e["start"] >= when(RULE_START)
        # A new entry while any earlier one was still open, even if both are closed now
        both = [x for x in entries if x is not e and x["start"] <= e["start"]
                and (x["open"] or x["end"] > e["start"])]
        if new and both:
            total = e["notional"] + sum(x["notional"] for x in both)
            alarms.append(f"Aurum aufgestockt am {day(e['start'])}: zusammen {usd(total)} USD")
        if e["notional"] > cap:
            text = f"{usd(e['notional'])} USD statt max. {usd(cap)}"
            if new:
                alarms.append(f"Aurum zu groß: {text} (Einstieg {day(e['start'])})")
            elif e["open"]:
                notes.append(f"Aurum-Altposition: {text}")

    for r in rows(fut_open, "positions"):
        if symbol(r) not in D2_MARKETS:
            continue
        checked += 1
        entry = num(r.get("entryPrice"), "Einstieg")
        if r.get("stopLoss") is None:
            alarms.append(f"D2 {r['symbol']}: kein Stop, Risiko nicht prüfbar")
            continue
        risk = num(r.get("quantity"), "Menge") * abs(entry - num(r["stopLoss"], "Stop"))
        if risk > D2_RISK * b * D2_TOLERANCE:
            alarms.append(f"D2 {r['symbol']} zu groß: Risiko {usd(risk)} statt max. {usd(D2_RISK * b)} USD")
    return {"alarms": alarms, "notes": notes, "checked": checked}


def main():
    p = argparse.ArgumentParser()
    for name in ("cfd-open", "cfd-closed", "fut-open", "balance"):
        p.add_argument("--" + name, required=True)
    a = p.parse_args()
    try:
        data = []
        for path in (a.cfd_open, a.cfd_closed, a.fut_open, a.balance):
            with open(path, encoding="utf-8") as f:
                data.append(json.load(f))
        out = check(*data, dt.datetime.now(dt.timezone.utc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        out = {"alarms": [f"Größenwächter konnte nicht prüfen: {error}"[:90]], "notes": [], "checked": 0}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

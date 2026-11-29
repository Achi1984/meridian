"""Meridian read-only OKX breakdown radar; report confirmed bars and incomplete coverage."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from math import isfinite
from pathlib import Path
from okx_rejection_paper import read

BAR = 900_000


def universe():
    active = {r["instId"] for r in read("public/instruments", instType="SWAP")
              if r["state"] == "live" and r["ctType"] == "linear" and r["settleCcy"] == "USDT"}
    losses = []
    tickers = read("market/tickers", instType="SWAP")
    received = int(time.time()*1000)
    for row in tickers:
        symbol = row["instId"]
        if symbol not in active or not row["open24h"] or not row["last"]:
            continue
        opening, last = float(row["open24h"]), float(row["last"])
        if 0 < last < opening and -2000 <= received - int(row["ts"]) < 180_000:
            losses.append((last / opening, symbol))
    if not losses:
        raise ValueError("No current loss ranking available")
    return sorted({"WLFI-USDT-SWAP", *(s for _, s in sorted(losses)[:20])})


def scan(symbol, first, end):
    bars = {}
    cursor = end
    while cursor > first - 96 * BAR:
        rows = read("market/history-candles", instId=symbol, bar="15m", after=cursor, limit=100)
        if not rows:
            break
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            raise ValueError("pagination stalled")
        cursor = oldest
        for row in rows:
            if row[-1] == "1":
                low, close, vol = map(float, (row[3], row[4], row[5]))
                if not all(map(isfinite,(low, close, vol))) or not 0 < low <= close or vol < 0:
                    raise ValueError("invalid candle")
                bars[int(row[0])] = low, close, vol
    alerts = []
    for t in range(first, end, BAR):
        history = [bars[t-i*BAR] for i in range(1,97)]
        base = median(v for _,_,v in history)
        _, close, vol = bars[t]
        if base > 0 and close < min(low for low,_,_ in history) and vol >= 2 * base:
            alerts.append(dict(instrument=symbol, closedAt=t+BAR, close=close, volumeMultiple=round(vol/base,2)))
    return alerts


def report(previous):
    now = int(time.time()*1000)
    end = now//BAR*BAR
    symbols = universe()
    cursors = previous.get("cursors", {})
    alerts = {(a["instrument"],a["closedAt"]):a for a in previous.get("alerts", [])
              if a["closedAt"] > end-96*BAR}
    errors = {}
    def check(symbol):
        first = max(end-96*BAR, min(cursors.get(symbol,end-4*BAR),end))
        return scan(symbol,first,end)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {s:pool.submit(check,s) for s in symbols}
        for symbol, job in jobs.items():
            try:
                for a in job.result():
                    alerts[symbol,a["closedAt"]] = a
                cursors[symbol] = end
            except Exception as exc:
                errors[symbol] = type(exc).__name__
    if len(errors) == len(symbols):
        raise ValueError("All instruments unavailable")
    return dict(asOf=now, symbols=symbols, cursors={s:cursors[s] for s in symbols if s in cursors},
                unavailable=errors, alerts=sorted(alerts.values(),key=lambda a:a["closedAt"]))


if __name__ == "__main__":
    path = Path("prior.json")
    print(json.dumps(report(json.loads(path.read_text()) if path.exists() else {}), allow_nan=False))

"""Forward tracker for pre-registered candidates (paper research only).

Variants (issue #2105): D2 Donchian 20/10, D3 Donchian 40/15, D2-OI (OI > 7 days before).
Only entries from FORWARD_START onward count. Data: data.binance.vision daily files.
Funding is not included here (daily funding files do not exist); D2 funding drag was
measured at roughly 0.2-0.4 % of equity per year.
Writes meridian-forward.json for the dashboard data branch.
"""
import csv
import datetime as dt
import io
import json
import sys
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from d2_funding import run

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX"]
FORWARD_START = dt.date(2026, 12, 16)
WARMUP_FROM = dt.date(2026, 9, 1)
KL = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1d/{s}-1d-{d}.zip"
MET = "https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"
VARIANTS = {
    "D2": {"n": 20, "m": 10, "oi": False, "label": "Donchian 20/10"},
    "D3": {"n": 40, "m": 15, "oi": False, "label": "Donchian 40/15"},
    "D2-OI": {"n": 20, "m": 10, "oi": True, "label": "Donchian 20/10 + OI-Filter"},
}


def get_zip_rows(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            rows = []
            for name in z.namelist():
                rows += list(csv.reader(io.TextIOWrapper(z.open(name))))
            return rows
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except Exception:
            continue
    return None


def days_until_yesterday(start):
    last = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(1)
    return [start + dt.timedelta(k) for k in range((last - start).days + 1)]


def load_bars(sym):
    def one(d):
        rows = get_zip_rows(KL.format(s=sym, d=d.isoformat()))
        if not rows:
            return None
        for r in rows:
            if r and r[0].isdigit():
                t = int(r[0])
                t = t // 1000 if t > 10**14 else t
                return (t, float(r[1]), float(r[2]), float(r[3]), float(r[4]), 0.0)
        return None
    with ThreadPoolExecutor(16) as ex:
        bars = [b for b in ex.map(one, days_until_yesterday(WARMUP_FROM)) if b]
    return sorted(bars)


def load_oi(sym):
    def one(d):
        rows = get_zip_rows(MET.format(s=sym, d=d.isoformat()))
        if not rows:
            return d, None
        head, last = rows[0], None
        if "sum_open_interest" not in head:
            return d, None
        k = head.index("sum_open_interest")
        for r in rows[1:]:
            if len(r) > k and r[k]:
                last = float(r[k])
        return d, last
    with ThreadPoolExecutor(16) as ex:
        res = dict(ex.map(one, days_until_yesterday(FORWARD_START - dt.timedelta(10))))
    return {d: v for d, v in res.items() if v is not None}


def day_of(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date()


def main(out_path):
    result = {"asOf": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "forwardStart": FORWARD_START.isoformat(), "fundingIncluded": False,
              "source": "issue #2105, scripts/backtest/forward_tracker.py", "variants": {}}
    data = {}
    for c in COINS:
        sym = c + "USDT"
        data[c] = (load_bars(sym), load_oi(sym))
        print(f"{sym}: {len(data[c][0])} bars, last {day_of(data[c][0][-1][0]) if data[c][0] else None}, "
              f"OI days {len(data[c][1])}", file=sys.stderr)
    for key, v in VARIANTS.items():
        coins, total_ret, total_trades = {}, 0.0, 0
        for c in COINS:
            bars, oi = data[c]
            if not bars:
                coins[c] = {"error": "no data"}
                continue

            def allow(ms, side, oi=oi, use_oi=v["oi"]):
                d = day_of(ms)
                if d < FORWARD_START - dt.timedelta(1):  # signal on 15.12. close -> entry 16.12.
                    return False
                if not use_oi:
                    return True
                now, before = oi.get(d), oi.get(d - dt.timedelta(7))
                return now is not None and before is not None and now > before

            eq, trades = run(bars, with_funding=False, allow=allow, n=v["n"], m=v["m"])
            pos = run.last_pos
            open_pos = None
            if pos:
                last_close = bars[-1][4]
                unreal = pos["side"] * (last_close / pos["entry"] - 1) * pos["frac"] * pos["eq0"]
                open_pos = {"side": "long" if pos["side"] == 1 else "short", "entry": pos["entry"],
                            "stop": round(pos["stop"], 6), "since": day_of(pos["d"]).isoformat(),
                            "unrealizedPct": round(100 * unreal, 2)}
            coins[c] = {"closedTrades": len(trades), "realizedPct": round(100 * (eq - 1), 2), "open": open_pos}
            total_ret += eq - 1
            total_trades += len(trades)
        result["variants"][key] = {"label": v["label"], "coins": coins,
                                   "avgRealizedPct": round(100 * total_ret / len(COINS), 2),
                                   "closedTrades": total_trades}
    with open(out_path, "w") as f:
        json.dump(result, f, indent=1)
    lines = [f"### Forward-Tracker ab {FORWARD_START} (Stand {result['asOf']})\n",
             "| Variante | abgeschl. Trades | Ø realisiert | offene Positionen |", "|---|---|---|---|"]
    for key, v in result["variants"].items():
        opens = ", ".join(f"{c} {x['open']['side']}" for c, x in v["coins"].items() if x.get("open"))
        lines.append(f"| {key} ({v['label']}) | {v['closedTrades']} | {v['avgRealizedPct']}% | {opens or '-'} |")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "meridian-forward.json")

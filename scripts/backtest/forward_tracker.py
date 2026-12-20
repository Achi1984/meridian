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
from d2_cluster_paper import CLUSTER_LIMIT, replay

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


def days_through(start, last):
    return [start + dt.timedelta(k) for k in range((last - start).days + 1)]


def load_bars(sym, last_day):
    def one(d):
        rows = get_zip_rows(KL.format(s=sym, d=d.isoformat()))
        if not rows:
            return None
        for r in rows:
            if r and r[0].isdigit():
                t = int(r[0])
                t = t // 1000 if t > 10**14 else t
                if day_of(t) != d or t % 86400000:
                    continue
                return (t, float(r[1]), float(r[2]), float(r[3]), float(r[4]), 0.0)
        return None
    with ThreadPoolExecutor(16) as ex:
        bars = [b for b in ex.map(one, days_through(WARMUP_FROM, last_day)) if b]
    return sorted(bars)


def load_oi(sym, last_day):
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
        res = dict(ex.map(one, days_through(FORWARD_START - dt.timedelta(10), last_day)))
    return {d: v for d, v in res.items() if v is not None}


def day_of(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date()


def bar_coverage(bars, expected):
    observed = {day_of(bar[0]) for bar in bars}
    last = max(observed, default=None)
    missing = [d for d in days_through(WARMUP_FROM, expected) if d not in observed]
    if not observed:
        status = "missing"
    elif missing and missing[0] < last:
        status = "gap"
    else:
        status = "stale" if last < expected else "current"
    return {"lastBarDay": last.isoformat() if last else None,
            "barStatus": status, "missingBarDays": len(missing)}


def main(out_path, now=None):
    # Freeze the UTC cutoff across all symbols, including runs crossing midnight.
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    expected = now.date() - dt.timedelta(1)
    result = {"asOf": now.isoformat(timespec="seconds"), "expectedBarDay": expected.isoformat(),
              "forwardStart": FORWARD_START.isoformat(), "fundingIncluded": False,
              "source": "issue #2105, scripts/backtest/forward_tracker.py", "variants": {}}
    data = {}
    for c in COINS:
        sym = c + "USDT"
        data[c] = (load_bars(sym, expected), load_oi(sym, expected))
        print(f"{sym}: {len(data[c][0])} bars, last {day_of(data[c][0][-1][0]) if data[c][0] else None}, "
              f"OI days {len(data[c][1])}", file=sys.stderr)
    cluster_events = []
    for key, v in VARIANTS.items():
        coins, total_ret, total_trades = {}, 0.0, 0
        for c in COINS:
            bars, oi = data[c]
            coverage = bar_coverage(bars, expected)
            if not bars:
                coins[c] = {**coverage, "error": "no data", "pendingExit": None}
                continue

            def allow(ms, side, oi=oi, use_oi=v["oi"]):
                d = day_of(ms)
                if d < FORWARD_START - dt.timedelta(1):  # signal on 15.12. close -> entry 16.12.
                    return False
                if not use_oi:
                    return True
                now, before = oi.get(d), oi.get(d - dt.timedelta(7))
                return now is not None and before is not None and now > before

            events = [] if key == "D2" else None
            eq, trades = run(bars, with_funding=False, allow=allow, n=v["n"], m=v["m"], events=events)
            for stamp, kind, side, entry, stop in events or ():
                cluster_events.append(dict(coin=c, date=day_of(stamp).isoformat(), kind=kind,
                                           side="long" if side == 1 else "short", entry=entry, stop=stop))
            pos = run.last_pos
            open_pos = None
            if pos:
                last_close = bars[-1][4]
                unreal = pos["side"] * (last_close / pos["entry"] - 1) * pos["frac"] * pos["eq0"]
                open_pos = {"side": "long" if pos["side"] == 1 else "short", "entry": pos["entry"],
                            "stop": round(pos["stop"], 6), "since": day_of(pos["d"]).isoformat(),
                            "unrealizedPct": round(100 * unreal, 2)}
            pending_exit = None
            if run.pending_exit:
                signal_day = day_of(bars[-1][0])
                pending_exit = {"signalDay": signal_day.isoformat(),
                                "expectedOpenDay": (signal_day + dt.timedelta(1)).isoformat()}
            coins[c] = {**coverage, "pendingExit": pending_exit, "closedTrades": len(trades),
                        "realizedPct": round(100 * (eq - 1), 2), "open": open_pos}
            total_ret += eq - 1
            total_trades += len(trades)
        result["variants"][key] = {"label": v["label"], "coins": coins,
                                   "avgRealizedPct": round(100 * total_ret / len(COINS), 2),
                                   "closedTrades": total_trades}
    incomplete = [c for c, row in result["variants"]["D2"]["coins"].items()
                  if row["barStatus"] != "current"]
    result["d2ClusterPaper"] = ({"status": "incomplete", "excludedMarkets": incomplete}
        if incomplete else {"status": "sizing_only", "limitPerSide": CLUSTER_LIMIT,
                            **replay(cluster_events)})
    with open(out_path, "w") as f:
        json.dump(result, f, indent=1)
    lines = [f"### Forward-Tracker ab {FORWARD_START} (Stand {result['asOf']})\n",
             "| Variante | abgeschl. Trades | Ø realisiert | offene Positionen |", "|---|---|---|---|"]
    for key, v in result["variants"].items():
        opens = ", ".join(f"{c} {x['open']['side']}" +
                          (f" (Ausstieg zum Open {x['pendingExit']['expectedOpenDay']} ausstehend)"
                           if x["pendingExit"] else "")
                          for c, x in v["coins"].items() if x.get("open"))
        lines.append(f"| {key} ({v['label']}) | {v['closedTrades']} | {v['avgRealizedPct']}% | {opens or '-'} |")
    for coin, row in result["variants"]["D2"]["coins"].items():
        if row["barStatus"] != "current":
            lines.append(f"\n**{coin} – Auswertung vorläufig** ({row['barStatus']}). "
                         f"Letzte Kerze {row['lastBarDay'] or '–'}, erwartet {expected} UTC, "
                         f"{row['missingBarDays']} fehlende Tageskerzen.")
    with open("summary.md", "a") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "meridian-forward.json")

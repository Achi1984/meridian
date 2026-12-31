"""TS59 Gegenrechnung: Kostenpuffer und Tageskonzentration (#3272).

Nur Rechnung auf den fixierten 39 Abschlüssen aus #3241 (Commit
593a4fb622d278d0165f1464038d866349da24c9), Datei trades.csv. Keine Markttests.
Netto = Brutto - Kosten - vorzeichenrichtiges Funding (funding_paid > 0 ist Kosten).
Kosten: algo = entry_fee + exit_fee; wld = fees + slippage.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 1e-9


def f(x):
    return float(x) if x not in ("", None) else 0.0


def load(path=None):
    with open(path or os.path.join(HERE, "trades.csv"), newline="") as fh:
        return list(csv.DictReader(fh))


def cost(r):
    if r["entry_fee"] != "":
        return f(r["entry_fee"]) + f(r["exit_fee"])
    return f(r["fees"]) + f(r["slippage"])


def net_calc(r, cost_mult=1.0):
    return f(r["gross"]) - cost_mult * cost(r) - f(r["funding_paid"])


def utc_day(ms):
    return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def exit_days(rows):
    return sorted({utc_day(r["exit_ms"]) for r in rows})


def analyse_account(rows):
    nets = [net_calc(r) for r in rows]
    maxdiff = max(abs(n - f(r["net"])) for n, r in zip(nets, rows))
    double = sum(net_calc(r, 2.0) for r in rows)
    ranked = sorted(nets, reverse=True)
    by_day = {}
    for r, n in zip(rows, nets):
        d = utc_day(r["exit_ms"])
        by_day[d] = by_day.get(d, 0.0) + n
    best_day = max(by_day, key=by_day.get)
    return {
        "trades": len(rows),
        "net_reported": sum(f(r["net"]) for r in rows),
        "net_recomputed": sum(nets),
        "max_abs_net_diff": maxdiff,
        "net_check_ok": maxdiff < TOL,
        "net_double_costs": double,
        "net_without_top3": sum(ranked[3:]),
        "best_exit_day": best_day,
        "best_exit_day_net": by_day[best_day],
        "net_without_best_day": sum(nets) - by_day[best_day],
    }


def analyse(rows):
    accounts = {}
    for r in rows:
        accounts.setdefault(r["strategy_id"], []).append(r)
    res = {k: analyse_account(v) for k, v in accounts.items()}
    algo = [k for k in accounts if k.startswith("algo-")]
    inter = None
    if len(algo) == 2:
        a, b = (set(exit_days(accounts[k])) for k in algo)
        inter = {"accounts": algo, "days": sorted(a & b), "only_first": sorted(a - b), "only_second": sorted(b - a)}
    return {"accounts": res, "algo_exit_day_intersection": inter}


if __name__ == "__main__":
    out = analyse(load(sys.argv[1] if len(sys.argv) > 1 else None))
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()

#!/usr/bin/env python3
"""Unabhängige Gegenrechnung ALGO 120/240 und WLD (M5, #3236).

Liest nur data/*.json (Auszug aus den fixierten Git-Ständen, siehe extract.py) und die
unveränderte variants.csv der Inventur. Rechnet alle Kennzahlen aus den Einzelabschlüssen neu.
Aufruf:  python3 -I audit.py  → schreibt results.json (deterministisch)
"""
import csv, json, math, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
INV = HERE.parent / "paper-inventory-2026-12-30"
FUND_MS = 8 * 3600 * 1000  # OKX-Abrechnung 0/8/16 UTC (Annahme, wird gegen die Daten geprüft)
KEYS = {"algo-120": "algo-120/V12.61", "algo-240": "algo-240/V12.67", "wld": "wld-breakout-forward/baseline"}


def load(name):
    return json.loads((HERE / "data" / f"{name}.json").read_text())


def stats(nets, initial):
    """Kennzahlen aus Nettoabschlüssen in Reihenfolge der Ausstiege."""
    n = len(nets)
    total = math.fsum(nets)
    wins = sorted((x for x in nets if x > 0), reverse=True)
    gp, gl = math.fsum(wins), -math.fsum(x for x in nets if x < 0)
    top3 = math.fsum(wins[:3])
    eq = peak = initial
    dd = 0.0
    dd_pct = 0.0
    for x in nets:
        eq += x
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        dd_pct = max(dd_pct, (peak - eq) / peak * 100)
    mean = total / n
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in nets) / (n - 1)) if n > 1 else float("nan")
    return {
        "n": n, "wins": len(wins), "net": total, "gross_profit": gp, "gross_loss": -gl,
        "profit_factor": gp / gl if gl else None,
        "top3_sum": top3, "top3_share_of_gross_profit": top3 / gp if gp else None,
        "top3_share_of_net": top3 / total if total > 0 else None,
        "net_ex_top3": total - top3,
        "max_dd_closed_usdt": dd, "max_dd_closed_pct": dd_pct,
        "mean": mean, "sd": sd, "t": mean / (sd / math.sqrt(n)) if sd and n > 1 else None,
        "flip_p": flip_p(nets),
    }


def flip_p(nets, mc=200_000):
    """Zweiseitiger Vorzeichen-Umkehr-Test auf Mittelwert 0 (exakt bis 16 Abschlüsse, sonst Monte Carlo, Seed 1)."""
    n, obs = len(nets), abs(math.fsum(nets))
    a = [abs(x) for x in nets]
    eps = 1e-9
    if n <= 16:
        hit = 0
        for mask in range(1 << n):
            s = math.fsum(v if mask >> i & 1 else -v for i, v in enumerate(a))
            hit += abs(s) >= obs - eps
        return hit / (1 << n)
    rng = random.Random(1)
    hit = sum(abs(math.fsum(v if rng.random() < .5 else -v for v in a)) >= obs - eps for _ in range(mc))
    return (hit + 1) / (mc + 1)


def algo(d):
    ex = d["exits"]
    nets = [e["net"] for e in ex]
    s = stats(nets, d["state"]["initial"])
    # Nachrechnung je Abschluss: Brutto, Gebühr-Sätze, Netto-Identität, Funding-Plausibilität
    gross_err = max(abs((e["price"] - e["entry"]) * e["qty"] - e["gross"]) for e in ex)
    net_err = max(abs(e["gross"] - e["entry_fee"] - e["exit_fee"] - e["funding"] - e["net"]) for e in ex)
    bp = [e["entry_fee"] / (e["entry"] * e["qty"]) * 1e4 for e in ex] + [e["exit_fee"] / (e["price"] * e["qty"]) * 1e4 for e in ex]
    fees = math.fsum(e["entry_fee"] + e["exit_fee"] for e in ex)
    funding = math.fsum(e["funding"] for e in ex)
    cross = [(e["exit_time"] // FUND_MS) - (e["at"] // FUND_MS) for e in ex]
    s.update({
        "gross": math.fsum(e["gross"] for e in ex), "fees": fees, "funding": funding,
        "fees_share_of_gross": fees / math.fsum(e["gross"] for e in ex),
        "fee_bp_min": min(bp), "fee_bp_max": max(bp),
        "recalc_gross_max_abs_err": gross_err, "recalc_net_max_abs_err": net_err,
        "funding_trades_nonzero": sum(e["funding"] != 0 for e in ex),
        "funding_trades_crossing": sum(c > 0 for c in cross),
        "funding_consistent": all((c > 0) == (e["funding"] != 0) for c, e in zip(cross, ex)),
        "funding_only_two_settlements": sum(cross),
        "state_net_matches": math.isclose(d["state"]["net"], s["net"], abs_tol=1e-6),
        "state_closed_matches": d["state"]["closed"] == s["n"], "open_position": d["state"]["position"],
        "entries": d["entries"], "span_days": (d["state"]["observed_until"] - d["state"]["start"]) / 86.4e6,
        "last_exit_ms": max(e["exit_time"] for e in ex),
        "entry_times": [e["at"] for e in ex],
    })
    if all("stress_fixed" in e for e in ex):
        s["stress_net"] = math.fsum(e["stress_fixed"] for e in ex)
    # Kosten-Stresstest: Gebühren verdoppeln
    s["net_double_fees"] = s["net"] - fees
    return s


def wld(d):
    led = d["ledger"]
    nets = [x["net"] for x in led]
    s = stats(nets, 1000)
    fees = math.fsum(x["fees"] for x in led)
    slip = math.fsum(x["slippage"] for x in led)
    fund = math.fsum(x["funding_paid"] for x in led)
    gross = math.fsum(x["gross"] for x in led)
    net_err = max(abs(x["gross"] - x["slippage"] - x["fees"] - x["funding_paid"] - x["net"]) for x in led)
    cross = [(x["exit_bar_ms"] // FUND_MS) - (x["entry_ms"] // FUND_MS) for x in led]
    lag = sorted((x["entry_receipt_ms"] - x["entry_ms"]) / 60000 for x in led)
    sm = d["summary"]
    g = d["gate60d"]["baseline"]
    s.update({
        "gross": gross, "fees": fees, "slippage": slip, "funding": fund,
        "fees_plus_slippage_share_of_gross": (fees + slip) / gross if gross > 0 else None,
        "recalc_net_max_abs_err": net_err,
        "summary_matches": all(math.isclose(sm[k], v, abs_tol=1e-6) for k, v in
                               (("net", s["net"]), ("fees", fees), ("slippage", slip), ("funding_paid", fund),
                                ("net_ex_top3", s["net_ex_top3"]))) and sm["trades"] == s["n"],
        "funding_trades_nonzero": sum(x["funding_paid"] != 0 for x in led),
        "funding_trades_crossing": sum(c > 0 for c in cross),
        "funding_consistent": all((c > 0) == (x["funding_paid"] != 0) for c, x in zip(cross, led)),
        "reasons": {r: sum(x["reason"] == r for x in led) for r in sorted({x["reason"] for x in led})},
        "long": sum(x["side"] == 1 for x in led), "short": sum(x["side"] == -1 for x in led),
        "expected_bars": (d["next_ms"] - d["start_ms"]) // 1800000, "forward_bars": d["forward_bars"],
        "catchup_bars": d["catchup_bars"], "catchup_share": d["catchup_bars"] / d["forward_bars"],
        "trades_with_catchup": sum(x["entry_catchup"] or x["exit_catchup"] for x in led),
        "entry_receipt_lag_min_median": lag[len(lag) // 2], "entry_receipt_lag_min_max": lag[-1],
        "span_days": (d["observed_ms"] - d["start_ms"]) / 86.4e6,
        "gate60d": {"period": d["gate60d"]["period"], "trades": g["trades"], "net": g["net"],
                    "net_ex_top3": g["net_ex_top3"], "net_per_trade": g["net"] / g["trades"],
                    "forward_net_per_trade": s["net"] / s["n"]},
        "last_exit_ms": max(x["exit_bar_ms"] for x in led),
    })
    return s


def compare(res, rows):
    """Abgleich mit der Inventur (variants.csv, unverändert)."""
    out = {}
    for k, sid in KEYS.items():
        r = next(x for x in rows if x["strategy_id"] == sid)
        s = res[k]
        pf = float(r["profit_factor"])
        out[k] = {
            "inventory": {"closed": int(r["closed"]), "net": float(r["net_closed"]), "pf": pf,
                          "ex_top3": float(r["ex_top3"]), "max_dd_pct": float(r["max_dd_pct"]),
                          "proxy_365_net": r["proxy_365_net"], "backtest": r["backtest"], "costs": r["costs"]},
            "match": {"closed": int(r["closed"]) == s["n"],
                      "net": math.isclose(float(r["net_closed"]), s["net"], abs_tol=1e-6),
                      "pf": math.isclose(pf, s["profit_factor"], abs_tol=1e-6),
                      "ex_top3": math.isclose(float(r["ex_top3"]), s["net_ex_top3"], abs_tol=1e-6)},
            "dd_closed_vs_inventory_pct": [s["max_dd_closed_pct"], float(r["max_dd_pct"])],
        }
    return out


def main():
    rows = list(csv.DictReader((INV / "variants.csv").open(newline="", encoding="utf-8")))
    res = {"algo-120": algo(load("algo-120")), "algo-240": algo(load("algo-240")), "wld": wld(load("wld-baseline"))}
    a, b = res["algo-120"]["entry_times"], res["algo-240"]["entry_times"]
    res["algo_overlap"] = {"entries_120": len(a), "entries_240": len(b), "shared": len(set(a) & set(b)),
                           "only_120": sorted(set(a) - set(b))}
    # Lab150 meldet für ALGO/2 dieselbe Reihe (gleiche Quelle, keine zweite Messung)
    lab = next(x for x in rows if x["strategy_id"] == "lab150/reversal/ALGO/2")
    res["algo_overlap"]["lab150_same_net_as_240"] = math.isclose(float(lab["net_closed"]), res["algo-240"]["net"], abs_tol=1e-6)
    res["inventory_compare"] = compare(res, rows)
    (HERE / "results.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return res


if __name__ == "__main__":
    main()

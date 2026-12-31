#!/usr/bin/env python3
"""TS83 unabhängige Tiefenkontrolle (#3317). Nur stdlib, Decimal, keine Fills.

Liest research/ts71/depth.json (#3312, 3e005060) und läuft die gespeicherten
Bücher bis zur Kontraktzahl ab. Rein rechnerisch, keine Ausführungsbehauptung.
Annahme: Budget in USDT (ALGO 1000, WLD 100), Nominal je Kontrakt = ctVal*ctMult.
Kontrakte = floor(Budget / (bester Preis * Kontraktwert)), auf lotSz abgerundet.
"""
import argparse
import json
import sys
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path

BUDGETS = {"ALGO-USDT-SWAP": Decimal("1000"), "WLD-USDT-SWAP": Decimal("100")}


def contracts_at_best(budget, best, spec):
    value = Decimal(spec["ctVal"]) * Decimal(spec["ctMult"])
    lot = Decimal(spec["lotSz"])
    n = (budget / (best * value) / lot).to_integral_value(ROUND_FLOOR) * lot
    return n, value


def walk(levels, contracts, value):
    """Verbraucht Stufen der Reihe nach. Gibt Stufen, Notional, Restmenge zurück."""
    left, used, notional = contracts, [], Decimal(0)
    for lvl in levels:
        if left <= 0:
            break
        price, size = Decimal(lvl[0]), Decimal(lvl[1])
        take = min(left, size)
        used.append({"preis": str(price), "angeboten": str(size), "genommen": str(take)})
        notional += take * price * value
        left -= take
    return used, notional, left


def side(item, direction, budget):
    spec, book = item["spec"], item["book"]
    levels = book["asks"] if direction == "kaufen" else book["bids"]
    best = Decimal(levels[0][0])
    n, value = contracts_at_best(budget, best, spec)
    res = {"richtung": direction, "bester_preis": str(best), "kontrakte": str(n)}
    if n < Decimal(spec["minSz"]):
        res["hinweis"] = "unter minSz"
        return res
    used, notional, left = walk(levels, n, value)
    res["stufen"] = len(used)
    res["stufen_detail"] = used
    res["nicht_gedeckt"] = str(left)
    if left > 0:
        res["hinweis"] = "Buchtiefe reicht nicht"
    filled = n - left
    if filled > 0:
        vwap = notional / (filled * value)
        res["vwap"] = str(vwap)
        res["notional_usdt"] = str(notional)
        over = notional - budget
        res["budgetverletzung"] = over > 0
        res["budget_abweichung_usdt"] = str(over)
        res["slippage_vs_best"] = str((vwap - best) / best * (1 if direction == "kaufen" else -1))
    return res


def analyse(data):
    out, ts = [], {}
    for item in data:
        name = item["instrument"]
        budget = BUDGETS[name]
        book = item["book"]
        ts[name] = int(book["ts"])
        out.append({
            "instrument": name,
            "budget_usdt": str(budget),
            "buch_ts": book["ts"],
            "anfrage_bis_empfang_ms": int(item["received"]) - int(item["request"]),
            "buch_bis_empfang_ms": int(item["received"]) - int(book["ts"]),
            "seiten": [side(item, d, budget) for d in ("kaufen", "verkaufen")],
        })
    names = list(ts)
    gap = abs(ts[names[0]] - ts[names[1]]) if len(names) == 2 else None
    return {"instrumente": out, "buchzeit_abstand_ms": gap, "fills": "keine behauptet"}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("pfad", nargs="?", default=str(Path(__file__).with_name("depth_3e005060.json")))
    args = p.parse_args(argv)
    data = json.loads(Path(args.pfad).read_text(), parse_float=Decimal)
    json.dump(analyse(data), sys.stdout, indent=1, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()

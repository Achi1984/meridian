"""TS67 · Unabhängige Risikonormierung (#3279). Nur Decimal, keine Markttests.

Eingabe: auszug-2898.csv (Auszug #2898, c28b9ca, alle Werte in Prozentpunkten).
Kennzahl: CAGR * 5 / vol  (CAGR hochskaliert auf 5 Pp Volatilität).
Vergleichsexposition: 5 / vol (Anteil des Kapitals, der 5 Pp Vol erzeugt).
"""
import csv
import sys
from decimal import Decimal, getcontext

getcontext().prec = 28
ZIEL_VOL = Decimal(5)
NEU, ALT = "RE134", "RE81"


def lade(pfad):
    with open(pfad, newline="") as f:
        return [{k: (Decimal(v) if k in ("cagr", "vol", "dd", "net") else v) for k, v in r.items()}
                for r in csv.DictReader(f)]


def norm(cagr, vol):
    if vol <= 0:
        raise ValueError("vol muss positiv sein")
    return cagr * ZIEL_VOL / vol


def expo(vol):
    if vol <= 0:
        raise ValueError("vol muss positiv sein")
    return ZIEL_VOL / vol


def paare(rows):
    idx = {(r["era"], r["cost"], r["lag"], r["model"]): r for r in rows}
    out = []
    for era in ("early", "late"):
        for cost in ("base", "stress"):
            for lag in ("1", "2"):
                a, n = idx[(era, cost, lag, ALT)], idx[(era, cost, lag, NEU)]
                ma, mn = norm(a["cagr"], a["vol"]), norm(n["cagr"], n["vol"])
                out.append({"era": era, "cost": cost, "lag": lag,
                            "m81": ma, "m134": mn, "delta": mn - ma,
                            "e81": expo(a["vol"]), "e134": expo(n["vol"]),
                            "anteil": expo(n["vol"]) / expo(a["vol"])})
    return out


def q(x, n=4):
    return str(x.quantize(Decimal(1).scaleb(-n)))


def tabelle(ps):
    z = ["| Ära | Kosten | Lag | M RE81 | M RE134 | Δ | 5/vol RE81 | 5/vol RE134 |", "|---|---|---|---|---|---|---|---|"]
    for p in ps:
        z.append(f"| {p['era']} | {p['cost']} | {p['lag']} | {q(p['m81'],3)} | {q(p['m134'],3)} | {q(p['delta'],3)} | {q(p['e81'],3)} | {q(p['e134'],3)} |")
    return "\n".join(z)


if __name__ == "__main__":
    print(tabelle(paare(lade(sys.argv[1] if len(sys.argv) > 1 else "auszug-2898.csv"))))

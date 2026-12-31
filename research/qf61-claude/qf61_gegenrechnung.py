#!/usr/bin/env python3
"""QF61-64 Gegenrechnung U (unabhängig) gegen G (Gruppen je Asset) bei C=10/0.055.

Aufruf: python3 qf61_gegenrechnung.py [eingabe.csv]
Nur Rechnung auf der Eingabedatei, keine Netzzugriffe, keine Orders.
"""
import csv, sys, os, json
from collections import defaultdict

C = 10 / 0.055
EPS = 1e-8


def asset(arm):
    return "ALGO" if arm.startswith("ALGO") else arm


def laden(pfad):
    with open(pfad, newline="") as f:
        zeilen = list(csv.DictReader(f))
    for i, z in enumerate(zeilen):
        z["i"] = i
        for k in ("start", "end"):
            z[k] = int(z[k])
        for k in ("net", "cost", "original", "ewma"):
            z[k] = float(z[k])
    return zeilen


def zuteilen(zeilen, modus):
    betrag = {}
    offen = []  # (end, betrag, asset)
    gruppen = defaultdict(list)
    for z in zeilen:
        gruppen[z["start"]].append(z)
    for s in sorted(gruppen):
        offen = [o for o in offen if o[0] > s]  # [start,end): bei end frei
        rest = max(0.0, C - sum(o[1] for o in offen))
        if rest < EPS:
            rest = 0.0
        zs = gruppen[s]
        if modus == "U":
            w = sum(z["ewma"] for z in zs)
            f = min(1.0, rest / w) if w > 0 else 0.0
            for z in zs:
                betrag[z["i"]] = z["ewma"] * f
        else:
            aktiv = {o[2] for o in offen}
            ga = defaultdict(list)
            for z in zs:
                ga[asset(z["arm"])].append(z)
            gw = {a: (0.0 if a in aktiv else max(z["ewma"] for z in g)) for a, g in ga.items()}
            sw = sum(gw.values())
            f = min(1.0, rest / sw) if sw > 0 else 0.0
            for a, g in ga.items():
                zuge = gw[a] * f
                se = sum(z["ewma"] for z in g)
                for z in g:
                    betrag[z["i"]] = zuge * z["ewma"] / se if se > 0 else 0.0
        for z in zs:
            b = betrag[z["i"]]
            if b < EPS:
                betrag[z["i"]] = b = 0.0
            if b > 0:
                offen.append((z["end"], b, asset(z["arm"])))
    return betrag


def kennzahlen(zeilen, betrag):
    r = dict(V=0.0, T=0.0, net=0.0, stress=0.0, n=0)
    for z in zeilen:
        b = betrag[z["i"]]
        r["V"] += b
        r["T"] += b * (z["end"] - z["start"]) / 3600000
        r["net"] += z["net"] * b / z["original"]
        r["stress"] += (z["net"] - z["cost"]) * b / z["original"]
        r["n"] += b > 0
    return r


def maxbelegung(zeilen, betrag):
    ev = []
    for z in zeilen:
        b = betrag[z["i"]]
        if b > 0:
            ev += [(z["start"], 1, b), (z["end"], 0, -b)]
    cur = mx = 0.0
    for _, _, d in sorted(ev):  # Freigabe (0) vor Belegung (1) bei gleicher Zeit
        cur += d
        mx = max(mx, cur)
    return mx


def main():
    pfad = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "eingabe.csv")
    zeilen = laden(pfad)
    res = {m: kennzahlen(zeilen, zuteilen(zeilen, m)) for m in "UG"}
    bel = {m: maxbelegung(zeilen, zuteilen(zeilen, m)) for m in "UG"}
    u, g = res["U"], res["G"]
    fv = min(u["V"], g["V"])
    ft = min(u["T"], g["T"])
    out = {"C": C, "zeilen": len(zeilen), "max_belegung": bel}
    for m, r in res.items():
        out[m] = dict(r, net_V=r["net"] * fv / r["V"], stress_V=r["stress"] * fv / r["V"],
                      net_T=r["net"] * ft / r["T"], stress_T=r["stress"] * ft / r["T"])
    out["diff_U_minus_G"] = {k: out["U"][k] - out["G"][k] for k in ("net", "stress", "net_V", "stress_V", "net_T", "stress_T")}
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    main()

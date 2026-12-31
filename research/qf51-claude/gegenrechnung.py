#!/usr/bin/env python3
"""QF51-54 Gegenrechnung ALGO-Los (#3321), korrigierte Fassung. Nur Rechenprüfung, keine Kerzen.

Aufruf: python3 gegenrechnung.py [eingabe.csv]
Referenz: Spalte joint als Nominal, original nur Bezugsnominal (Skalierung linear).
Vergleich: EWMA-Anforderung mit gemeinsamem Stressbudget, jeder Teilbetrag
wird mit seinem eigenen end frei, Intervall [start,end).
"""
import csv, sys, os

BUDGET = 10.0
STRESS = 0.05 + 0.005          # 5 % adverse + 50 bp Kosten
CAP = BUDGET / STRESS          # 181.818... USDT nominal


def lade(pfad):
    rows = []
    with open(pfad, newline="") as f:
        for i, r in enumerate(csv.DictReader(f)):
            rows.append(dict(idx=i, asset="ALGO" if r["arm"].startswith("ALGO") else "WLD", arm=r["arm"],
                             start=int(r["start"]), end=int(r["end"]),
                             net=float(r["net"]), cost=float(r["cost"]), original=float(r["original"]),
                             ewma=float(r["ewma"]), joint=float(r["joint"])))
    return rows


def kennzahlen(rows, nom):
    """Summen und Spitzen bei Belegung [start,end)."""
    f = [nom[r["idx"]] / r["original"] for r in rows]
    net = sum(r["net"] * k for r, k in zip(rows, f))
    cost = sum(r["cost"] * k for r, k in zip(rows, f))
    out = dict(net=net, cost=cost, stress=net - cost, nominal_summe=sum(nom.values()))
    ts = sorted({r["start"] for r in rows})
    for name, flt in (("gesamt", lambda r: True), ("ALGO", lambda r: r["asset"] == "ALGO"), ("WLD", lambda r: r["asset"] == "WLD")):
        out["spitze_" + name] = max((sum(nom[r["idx"]] for r in rows if flt(r) and r["start"] <= t < r["end"]) for t in ts), default=0.0)
    out["netto_ALGO"] = sum(r["net"] * k for r, k in zip(rows, f) if r["asset"] == "ALGO")
    out["netto_WLD"] = sum(r["net"] * k for r, k in zip(rows, f) if r["asset"] == "WLD")
    out["stress_ALGO"] = sum((r["net"] - r["cost"]) * k for r, k in zip(rows, f) if r["asset"] == "ALGO")
    out["stress_WLD"] = sum((r["net"] - r["cost"]) * k for r, k in zip(rows, f) if r["asset"] == "WLD")
    out["aktiv_zeilen"] = sum(1 for v in nom.values() if v > 0)
    return out


def vergleich(rows):
    nom = {r["idx"]: 0.0 for r in rows}
    aktiv = []                      # (end, idx)
    algo_bis = []                   # Enden aktiver ALGO-Teile
    blockiert = []
    for t in sorted({r["start"] for r in rows}):
        aktiv = [(e, i) for e, i in aktiv if e > t]
        algo_bis = [e for e in algo_bis if e > t]
        rest = CAP - sum(nom[i] for _, i in aktiv)
        if abs(rest) < 1e-8:
            rest = 0.0
        rest = max(rest, 0.0)
        neu = [r for r in rows if r["start"] == t]
        algo = [r for r in neu if r["asset"] == "ALGO"]
        wld = [r for r in neu if r["asset"] == "WLD"]
        if algo and algo_bis:       # zweites ALGO-Los gesperrt
            blockiert += [r["idx"] for r in algo]
            algo = []
        gruppen = []
        if algo:
            gruppen.append(("ALGO", algo, max(r["ewma"] for r in algo)))
        if wld:
            gruppen.append(("WLD", wld, sum(r["ewma"] for r in wld)))
        total = sum(g[2] for g in gruppen)
        k = 1.0 if total <= rest else (rest / total if total else 0.0)
        for name, mitglieder, anf in gruppen:
            los = anf * k
            s = sum(r["ewma"] for r in mitglieder)
            for r in mitglieder:
                v = los * r["ewma"] / s
                v = 0.0 if v < 1e-8 else v
                nom[r["idx"]] = v
                if v > 0:
                    aktiv.append((r["end"], r["idx"]))
                    if name == "ALGO":
                        algo_bis.append(r["end"])
    return nom, blockiert


def main():
    pfad = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "eingabe.csv")
    rows = lade(pfad)
    ref = {r["idx"]: r["joint"] for r in rows}
    nom, blk = vergleich(rows)
    print(f"Cap = {BUDGET}/{STRESS:.3f} = {CAP:.6f} USDT nominal; Zeilen: {len(rows)}")
    for name, n in (("Referenz joint", ref), ("Vergleich EWMA", nom)):
        k = kennzahlen(rows, n)
        print(f"\n{name}")
        for key, v in k.items():
            print(f"  {key:15s} {v:.6f}" if isinstance(v, float) else f"  {key:15s} {v}")
        print(f"  max. Stressverlust (Spitze gesamt*{STRESS:.3f}) {k['spitze_gesamt'] * STRESS:.6f} USDT")
    print("\nBlockierte ALGO-Zeilen (Index/Arm/start):", [(i, rows[i]["arm"], rows[i]["start"]) for i in blk])
    print("\nVergleich je Zeile (idx arm nominal):")
    for r in rows:
        print(f"  {r['idx']:2d} {r['arm']:8s} {nom[r['idx']]:.6f}")


if __name__ == "__main__":
    main()

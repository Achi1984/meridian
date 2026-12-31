"""QF29 (#3283), nur historische Endstände und Wochen-Drawdown.

Aufruf: python -I qf29.py PFAD/weeks.csv   (TS41 0530aea, research/ts151/ts41/weeks.csv)
Mischung 50:50 aus residual und raw je Woche, wöchentlich zurückgesetzt, ohne
zusätzliche Umschichtungskosten. Fälle: net (TS41 mittlere Abrechnung), stress,
und Entfall der fünf besten Wochen (je Reihe, stabil, früheste zuerst; wie risk.py).
Start 1.000 USD, Drawdown an Wochengrenzen ab Startwert. Keine Pfadsimulation.
"""
import csv, hashlib, sys

SHA = "0f63e9bc0bd2878b089d6d9cdffcdcfbed1afbb0c21313c6391060f7154f4a5f"


def load(path):
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != SHA:
        sys.exit("weeks.csv: SHA-256 abweichend")
    out = {"residual": [], "raw": []}
    for r in csv.DictReader(raw.decode().splitlines()):
        out[r["model"]].append((r["entry"], float(r["net"]), float(r["stress"])))
    if len(out["residual"]) != 53 or [x[0] for x in out["residual"]] != [x[0] for x in out["raw"]]:
        sys.exit("53 gleiche Wochen je Modell erwartet")
    return out


def stats(rets):
    e = peak = 1.0
    dd = 0.0
    for r in rets:
        e *= 1 + r
        peak = max(peak, e)
        dd = max(dd, 1 - e / peak)
    return round(1000 * e, 2), round(-100 * dd, 2)


def drop_top5(rets):
    top = sorted(range(len(rets)), key=lambda i: -rets[i])[:5]  # stabil: früheste zuerst
    return [r for i, r in enumerate(rets) if i not in top]


def main(path):
    d = load(path)
    series = {"residual": d["residual"], "raw": d["raw"]}
    series["mix 50:50"] = [(a[0], (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
                           for a, b in zip(d["residual"], d["raw"])]
    print("Reihe | Fall | Ende USD | max. Wochen-Drawdown %")
    for name, rows in series.items():
        for case, idx in (("net", 1), ("stress", 2)):
            r = [x[idx] for x in rows]
            print(name, case, *stats(r), sep=" | ")
            print(name, case + " ohne Top 5", *stats(drop_top5(r)), sep=" | ")


if __name__ == "__main__":
    main(sys.argv[1])

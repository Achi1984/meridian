#!/usr/bin/env python3
"""TS96 · Unabhängige Nominalprüfung (#3339). Nur stdlib, keine PnL.

Quelle: research/qf51/lots.csv aus PR #3330 auf Commit 565dbbea… (GitHub API).
Nominal(t) = Summe der shared-Teilbeträge aller Lots mit start <= t < end.
Szenarien (mit durchgehendem Momentum ab 08.12.2026 00:00 UTC bis Ende der Daten):
  A = shared + 1000
  B = shared/2 + 5/0,055
Stressverlust = Nominal * (Kursschock + 0,5 % Kosten); Schocks 5 % und 10 %.
Gezählt wird die Zeit mit Verlust > 10 USDT, getrennt vor/ab 29.12.2026 00:00 UTC.
"""
import argparse
import csv
import io
import json
import sys
import urllib.request
from datetime import datetime, timezone

REPO = "Achi1984/meridian"
SHA = "565dbbeab422113d575daf38ca2db2eb6a52223c"
PR = 3330
PATH = "research/qf51/lots.csv"
MOMENTUM_START = int(datetime(2026, 12, 8, tzinfo=timezone.utc).timestamp() * 1000)
SPLIT = int(datetime(2026, 12, 29, tzinfo=timezone.utc).timestamp() * 1000)
FEE = 0.005
LIMIT = 10.0
SHOCKS = (0.05, 0.10)
MOMENTUM_A = 1000.0
MOMENTUM_B = 5 / 0.055


def fetch(path=PATH, sha=SHA):
    """Rohdatei per GitHub API; Token aus GITHUB_TOKEN/GH_TOKEN, falls gesetzt."""
    import os
    url = f"https://api.github.com/repos/{REPO}/contents/{path}?ref={sha}"
    h = {"Accept": "application/vnd.github.raw", "User-Agent": "ts96-pruefung"}
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode()


def parse(text):
    return [(int(r["start"]), int(r["end"]), float(r["shared"]))
            for r in csv.DictReader(io.StringIO(text))]


def segments(lots):
    """Stückweise konstante shared-Summe [t0,t1) über [MOMENTUM_START, Datenende)."""
    end = max(e for _, e, _ in lots)
    pts = {MOMENTUM_START, end}
    for s, e, _ in lots:
        for t in (s, e):
            if MOMENTUM_START <= t <= end:
                pts.add(t)
    pts = sorted(pts)
    out = []
    for a, b in zip(pts, pts[1:]):
        out.append((a, b, sum(v for s, e, v in lots if s <= a < e)))
    return out, end


def peak(lots):
    """Spitze der shared-Summe (ohne Momentum) über alle Lots, Intervalle [start,end)."""
    ev = sorted({t for s, e, _ in lots for t in (s, e)})
    best = (0.0, None, None)
    for a, b in zip(ev, ev[1:]):
        v = sum(x for s, e, x in lots if s <= a < e)
        if v > best[0] + 1e-12:
            best = (v, a, b)
    return best


def hours_over(segs, f, shock):
    """(Stunden vor Split, Stunden ab Split) mit Verlust > LIMIT."""
    pre = post = 0
    for a, b, sh in segs:
        if f(sh) * (shock + FEE) > LIMIT:
            # Segment am Split teilen
            lo, hi = a, min(b, SPLIT)
            pre += max(0, hi - lo)
            lo, hi = max(a, SPLIT), b
            post += max(0, hi - lo)
    return pre / 3.6e6, post / 3.6e6


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def analyse(lots):
    segs, end = segments(lots)
    pk, pa, pb = peak(lots)
    scen = {"A: shared+1000": lambda s: s + MOMENTUM_A,
            "B: shared/2+5/0,055": lambda s: s / 2 + MOMENTUM_B}
    res = {"datenende": end, "spitze_shared": pk, "spitze_von": pa, "spitze_bis": pb,
           "spitze_mit_momentum": {k: f(pk) for k, f in scen.items()}, "stunden": {}}
    for k, f in scen.items():
        for sh in SHOCKS:
            res["stunden"][f"{k} | {sh:.0%}+0,5%"] = hours_over(segs, f, sh)
    res["max_nominal"] = {k: max(f(s) for _, _, s in segs) for k, f in scen.items()}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="lokale CSV statt GitHub API (nur Test)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    text = open(a.file).read() if a.file else fetch()
    r = analyse(parse(text))
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print(f"Quelle: PR #{PR} @ {SHA[:8]} {PATH}" if not a.file else f"Datei: {a.file}")
    print(f"Datenende (max end): {iso(r['datenende'])} UTC")
    print(f"Spitze shared: {r['spitze_shared']:.2f} USDT [{iso(r['spitze_von'])}, {iso(r['spitze_bis'])})")
    for k, v in r["spitze_mit_momentum"].items():
        print(f"  Spitze mit Momentum {k}: {v:.2f}")
    for k, v in r["max_nominal"].items():
        print(f"  Max Nominal im Fenster {k}: {v:.2f}")
    print("Stunden über 10 USDT Stressverlust (vor 29.12. | ab 29.12. UTC):")
    for k, (p, q) in r["stunden"].items():
        print(f"  {k}: {p:.2f} h | {q:.2f} h")
    return 0


if __name__ == "__main__":
    sys.exit(main())

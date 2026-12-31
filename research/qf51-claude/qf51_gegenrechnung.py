#!/usr/bin/env python3
"""QF51-54 Gegenrechnung ALGO-Los (#3321). Reine Rechenpruefung aus dem CSV, keine Kerzen.

Annahmen (Auftragstext, Auslegung dokumentiert in README.md):
- Stressbudget 10 USDT; Stress je Nominal = 5 % adverse + 50 bp Kosten = 0,055
  -> gemeinsames Nominalbudget 10/0,055.
- Original: Bezugsnominal (Spalte original), Netto wie im CSV.
- Vergleich: Einstiege mit gleichem start im selben Asset bilden ein Los
  (ALGO 120/240) = max(ewma), proportional zu ewma geteilt. Ein spaeterer Einstieg
  mit anderem start im selben Asset, waehrend [start,end) eines offenen Einstiegs,
  wird blockiert (Nominal 0). Gleichzeitige Assetgruppen teilen den Rest
  (Budget minus offene Nominale) anteilig, keine Aufstockung.
  Netto linear skaliert (inkl. Kosten); Stressnetto = (net-cost) linear skaliert.
- Offene Kursverluste = Nominal*0,055 je Asset und gemeinsam (Worst-Case-Modell);
  Warnung ab 10 USDT.
"""
import csv, sys, collections
BUD = 10.0; RATE = 0.055; CAP = BUD / RATE; WARN = 10.0

def load(p):
    rows = []
    for r in csv.DictReader(open(p)):
        for k in ('start','end','known'): r[k] = int(r[k])
        for k in ('net','cost','original','ewma','limit','joint'): r[k] = float(r[k])
        r['asset'] = 'ALGO' if r['arm'].startswith('ALGO') else r['arm']
        rows.append(r)
    return rows

def compare(rows):
    for r in rows: r['nom'] = 0.0; r['blocked'] = False
    # Einstiegsgruppen je (asset,start), zeitlich sortiert
    groups = collections.defaultdict(list)
    for r in rows: groups[(r['asset'], r['start'])].append(r)
    order = sorted(groups, key=lambda k: (k[1], k[0]))
    open_pos = []  # (asset,end,nom)
    # gleichzeitige Assetgruppen mit gleichem start gemeinsam behandeln
    i = 0
    while i < len(order):
        s = order[i][1]; batch = []
        while i < len(order) and order[i][1] == s: batch.append(order[i]); i += 1
        open_pos = [p for p in open_pos if p[1] > s]
        req = {}
        for k in batch:
            g = groups[k]
            if any(p[0] == k[0] for p in open_pos):
                for r in g: r['blocked'] = True
                continue
            req[k] = max(r['ewma'] for r in g)
        rest = max(CAP - sum(p[2] for p in open_pos), 0.0)
        tot = sum(req.values())
        f = 1.0 if tot <= rest else rest / tot if tot else 0.0
        for k, q in req.items():
            lot = q * f; g = groups[k]; se = sum(r['ewma'] for r in g)
            for r in g: r['nom'] = lot * r['ewma'] / se
            open_pos.append((k[0], max(r['end'] for r in g), lot))

def peaks(rows, nomkey):
    ev = sorted({r['start'] for r in rows})
    best = {'ges': (0, 0)}; per = collections.defaultdict(float)
    for s in ev:
        act = [r for r in rows if r['start'] <= s < r['end']]
        n = lambda a: sum(nomkey(r) for r in act if a is None or r['asset'] == a)
        if n(None) > best['ges'][0]: best['ges'] = (n(None), s)
        for a in {r['asset'] for r in rows}: per[a] = max(per[a], n(a))
    return best['ges'], dict(per)

def summ(rows, nomkey, label):
    net = sum(r['net'] * nomkey(r) / r['original'] for r in rows)
    sn = sum((r['net'] - r['cost']) * nomkey(r) / r['original'] for r in rows)
    (pn, ps), per = peaks(rows, nomkey)
    print(f'## {label}')
    print(f'Netto gesamt: {net:.4f} | Stressnetto: {sn:.4f}')
    print(f'Spitze Nominal gesamt: {pn:.2f} (start {ps}) | offener Stressverlust: {pn*RATE:.2f} USDT'
          + (' WARNUNG >= 10 (Eintrittssperre bis flach)' if pn*RATE >= WARN - 1e-9 else ' unter 10'))
    for a, v in sorted(per.items()):
        print(f'  Spitze {a}: Nominal {v:.2f}, Stressverlust {v*RATE:.2f} USDT')
    for a in sorted({r['asset'] for r in rows}):
        sub = [r for r in rows if r['asset'] == a]
        print(f'  {a}: n={len(sub)} Netto {sum(r["net"]*nomkey(r)/r["original"] for r in sub):.4f}'
              f' Stress {sum((r["net"]-r["cost"])*nomkey(r)/r["original"] for r in sub):.4f}')
    for arm in sorted({r['arm'] for r in rows}):
        sub = [r for r in rows if r['arm'] == arm]
        print(f'  Arm {arm}: Netto {sum(r["net"]*nomkey(r)/r["original"] for r in sub):.4f}')

if __name__ == '__main__':
    rows = load(sys.argv[1]); compare(rows)
    print(f'Budget nominal max: {CAP:.4f}; Zeilen {len(rows)}')
    summ(rows, lambda r: r['original'], 'Original joint (Bezugsnominal)')
    summ(rows, lambda r: r['nom'], 'Vergleich (gemeinsames Los, 10 USDT Stressbudget)')
    summ(rows, lambda r: r['joint'], 'CSV-Spalte joint (Referenz, nur Gegenprobe)')
    print('## Vergleich je Zeile (nom gegen CSV joint/limit)')
    for r in rows:
        print(f"{r['arm']:8} {r['start']} nom={r['nom']:8.3f} blockiert={int(r['blocked'])} csv_joint={r['joint']:8.3f} csv_limit={r['limit']:6.1f}")

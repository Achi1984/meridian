"""Concentration checks for a retrospectively selected strategy."""
import csv
from collections import defaultdict
from datetime import datetime,timezone
from math import fsum
from pathlib import Path
import sys
from report102 import load,simulate,FIRST,LAST


def main(folder,out):
    meta,p=load(folder)
    lines=['# V12.99 · Abhängigkeit von Einzelgewinnen','',
           'Rückblickend ausgewählt wurden 0,65 und die verfügbaren Top-50-Märkte. Beiträge nach Coin und Monat enthalten nur abgeschlossene Trades. Das Gesamtresultat und der neue Lauf ohne den stärksten Coin enthalten auch offene Positionen. Alle Beträge in USDT.','']
    for method in ('maker','queue','taker'):
        ledger=[]
        m=simulate(p,FIRST,LAST,p[0],.65,method,ledger=ledger)
        assert abs(fsum(r['net'] for r in ledger)-m['realized'])<1e-6
        groups=defaultdict(list)
        months=defaultdict(list)
        for r in ledger:
            groups[r['coin']].append(r)
            months[datetime.fromtimestamp(r['exit_ms']/1000,timezone.utc).strftime('%Y-%m')].append(r)
        ranked=sorted(groups,key=lambda c:-fsum(x['net'] for x in groups[c]))
        other=simulate(p,FIRST,LAST,set(p[0])-{ranked[0]},.65,method)
        stress_top=sorted((r['net']-r['cost'] for r in ledger if r['net']>r['cost']),reverse=True)[:3]
        lines += ['## '+method,'',
                  f"Netto {m['net']:+.2f}. Ohne {ranked[0]} bei neuer Platzvergabe {other['net']:+.2f}. Bei doppelten Handelskosten ohne die drei größten abgeschlossenen Gewinner im ursprünglichen Lauf {m['stress']-fsum(stress_top):+.2f}.",'']
        for label,keys,items in [('Monat',sorted(months),months),('Coin',ranked,groups)]:
            lines += [f'| {label} | Abschlüsse | Netto | Stress |','|---|---:|---:|---:|']
            for key in keys:
                rr=items[key]
                lines.append(f"| {key} | {len(rr)} | {fsum(x['net'] for x in rr):+.2f} | {fsum(x['net']-x['cost'] for x in rr):+.2f} |")
            lines+=['']
    (out/'CONCENTRATION.md').write_text('\n'.join(lines))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))

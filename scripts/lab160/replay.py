"""One historical report. No reading or writing trading accounts."""
import json
from pathlib import Path
import panel
import longs
import shorts
from portfolio import equal,combine,budget

NAMES={'fixed':'Long 1,5 %','regime':'Long 1,5 % + Trend','adaptive':'Long dynamisch',
       'both':'Long dynamisch + Trend','compound':'Short variabel','constant':'Short fix',
       'blend':'Mix 50/50','limited':'Mix begrenzt'}


def sample(data,start,end):
    hours=(end-start)//panel.src.HOUR
    long={c:longs.run(b,r,start,end) for c,(b,r,_) in data.items()}
    short={c:shorts.run(*data[c][:2],start,end) for c in panel.TRIO}
    totals={k:equal([a[k] for a in long.values()],hours) for k in next(iter(long.values()))}
    for model,k in [('compound','compound'),('fixed','constant')]:
        totals[k]=equal([a[model] for a in short.values()],hours)
    totals['blend']=equal([totals['fixed'],totals['compound']],hours)
    return totals,long,short


def compact(rows):
    return {k:{f:v for f,v in r.items() if not f.endswith('curve')} for k,r in rows.items()}


def window(data,n):
    start=panel.END-n*panel.DAY
    train=sample(data,start-60*panel.DAY,start)[0]['blend']
    weight=budget(train)
    totals,long,short=sample(data,start,panel.END)
    totals['limited']=combine([(weight,totals['blend'])],24*n)
    return dict(start=start,weight=weight,totals=compact(totals),
                long={c:compact(a) for c,a in long.items()},short={c:compact(a) for c,a in short.items()})


def render(doc):
    lines=['# Meridian V12.156–160 · Historische Portfolios','',
           'Binance USD-M bis 30. November 2026 UTC einschließlich. Überlappende Zeiträume. '
           'Je Vergleich 1.000 USDT, keine Übernahme aus Vorwärtstests. '
           'Long über acht Märkte und Short über BTC, ICP und ETC jeweils zu gleichen Startanteilen.',
           '', 'Long mit vier Stunden Haltedauer und 7 Basispunkten je Seite für Gebühren und Slippage. '
           'Trend setzt einen positiven 24-Stunden-Ertrag vor der Signalstunde voraus. '
           'Dynamische Schwelle aus vier Standardabweichungen der vorherigen 96 Viertelstundenrenditen, begrenzt auf 0,5 bis 2 %. '
           'Short mit 5 Basispunkten Gebühr und 3 Basispunkten Slippage je Seite und 0,5 % Risiko vom aktuellen oder anfänglichen Kapital.',
           '', 'Funding zu historischen Sätzen auf den Kerzeneröffnungskurs. Offene Positionen zum Schlusskurs mit Ausstiegsreserve. '
           'Stress verdoppelt Handelskosten bei denselben Mengen. Ohne 3 entfernt die größten geschlossenen Nettogewinner '
           'des Portfolios ohne Ersatz. Rückgang auf Stundenbasis. Keine Ausführungsgarantie.',
           '', 'Der Mix teilt das Startgeld zwischen Long 1,5 % und Short variabel. '
           'Die begrenzte Variante setzt höchstens 80 % ein und reduziert den Anteil weiter, wenn die Standardabweichung '
           'der täglichen Nettoergebnisse im 60-Tage-Vorlauf 10 USDT nach Skalierung übersteigen würde. '
           'Rest als unverzinste Reserve. Keine garantierte Verlustgrenze.']
    for n,w in doc['windows'].items():
        lines+=['',f"## {n} Tage · begrenzter Einsatz {100*w['weight']:.1f} %",'',
                '| Variante | Zu | Offen | Netto | Stress | Ohne 3 | Rückgang % | Kosten | Funding |',
                '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,r in w['totals'].items():
            lines.append(f"| {NAMES[k]} | {r['closed']} | {r['open']} | {r['net']:+.2f} | {r['stress']:+.2f} | "
                         f"{r['without3']:+.2f} | {r['dd']:.2f} | {r['fees']+r['slippage']:.2f} | {r['funding']:+.2f} |")
        lines+=['','Einzelmärkte auf jeweils 1.000 USDT normalisiert.','',
                '| Markt | Long fix | + Trend | Dynamisch | + Trend | Short variabel | Short fix |','|---|---:|---:|---:|---:|---:|---:|']
        for c,a in w['long'].items():
            values=[a[k]['net'] for k in ('fixed','regime','adaptive','both')]
            values.extend(w['short'][c][k]['net'] if c in w['short'] else None for k in ('compound','fixed'))
            lines.append('| '+c+' | '+' | '.join('–' if x is None else f'{x:+.2f}' for x in values)+' |')
    return '\n'.join(lines+['','[Daten, Zeitfenster und Prüfsummen](report.json)',''])


if __name__=='__main__':
    data=panel.load()
    doc=dict(start=panel.START,end_exclusive=panel.END,sources={c:d[2] for c,d in data.items()},windows={})
    for n in (365,180,90):
        w=doc['windows'][str(n)]=window(data,n)
        print(n,{k:round(r['net'],2) for k,r in w['totals'].items()},flush=True)
    Path('result/report.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
    Path('result/Dashboard.md').write_text(render(doc))

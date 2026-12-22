"""Fixed protocol for retrospective short research. No account access."""
from collections import Counter
import csv
from datetime import datetime,timezone
import json
from math import fsum,isclose,sqrt
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab160 import panel,portfolio,shorts
from lab150 import short
import signals
import engine

H=short.HOUR
D=24*H
END=panel.END
COINS=panel.TRIO
# maker mode, quality, BTC state, adaptive exit
RULES={'control':(0,0,0,0),'maker':(1,0,0,0),'strict':(2,0,0,0),
       'quality':(0,1,0,0),'btc':(0,0,1,0),'exit':(0,0,0,1),
       'filtered':(0,1,1,1),'combined':(2,1,1,1)}
NAMES=dict(control='Kontrolle',maker='Maker',strict='Maker streng',quality='Qualität',
           btc='BTC-Phase',exit='Ausstieg',filtered='Beide Filter + Ausstieg',
           combined='Zusätzlich Maker streng',cash='Pause',hold='Long halten',passive='Short halten',choice='Auswahl')


def stamp(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m-%d')


def hold(bars,rates,start,end,side=1):
    hist=short._hourly(bars,start,end)
    entry=hist[start][0]
    qty=1000/entry
    curve=[]
    funding=0.
    for t,(o,_,_,c) in hist.items():
        if t!=start:
            funding-=side*qty*o*rates.get(t,0.)
        costs=qty*(entry+c)*.0008
        curve.append(side*qty*(c-entry)-costs+funding)
    return dict(curve=curve,net=curve[-1],stress=curve[-1]-costs,fees=costs,funding=funding,
                closed=0,open=1,top3=[])


def sample(data,start,end):
    hours=(end-start)//H
    full=set(range(start,end,H))
    rows={k:[] for k in (*RULES,'hold','passive')}
    for coin in COINS:
        bars,rates,_=data[coin]
        quality,regime,moods=signals.filters(bars,data['BTC'][0],start,end)
        for k,(maker,q,b,a) in RULES.items():
            allowed=(quality if q else full)&(regime if b and coin!='BTC' else full)
            r=engine.run(bars,rates,start,end,allowed,maker=maker,adaptive=bool(a))
            if k=='control':
                ref=shorts.run(bars,rates,start,end)['compound']
                for field in ('net','stress','funding','closed','open','fees','slippage'):
                    if not isclose(r[field],ref[field],abs_tol=1e-7):
                        raise ValueError(f'control drift {coin} {field}')
            rows[k].append(r)
        rows['hold'].append(hold(bars,rates,start,end))
        rows['passive'].append(hold(bars,rates,start,end,-1))
    result={}
    for k,legs in rows.items():
        r=portfolio.equal(legs,hours)
        for f in ('attempts','posted','fills'):
            r[f]=sum(leg.get(f,0) for leg in legs)
        r['markets']={c:{f:v for f,v in leg.items() if f!='curve'} for c,leg in zip(COINS,legs)}
        result[k]=r
    result['cash']=dict(net=0,stress=0,without3=0,curve=[0.]*hours,dd=0,closed=0,open=0,
                        attempts=0,posted=0,fills=0,top3=[],funding=0,fees=0,slippage=0)
    return result,moods


def select(train):
    # Only the stricter maker model is eligible. No tuning on evaluation marks.
    eligible=[k for k in RULES if k!='maker' and train[k]['closed']>=30 and
              min(train[k]['stress'],train[k]['without3'],train[k]['net'])>0]
    return max(eligible,key=lambda k:train[k]['stress'],default='cash')


def summary(legs):
    # Independent 1,000 USDT monthly resets. Liquidation reserve at each boundary.
    total=dd=0.
    peak=1000.
    daily=[]
    for r in legs:
        prev=0.
        for i,v in enumerate(r['curve'],1):
            equity=1000+total+v
            peak=max(peak,equity)
            dd=max(dd,100*(1-equity/peak))
            if i%24==0:
                daily.append(v-prev)
                prev=v
        total+=r['net']
    mean=fsum(daily)/len(daily)
    x=[a-mean for a in daily]
    # Newey-West variance for the mean with five daily lags.
    variance=fsum(a*a for a in x)+2*fsum((1-i/6)*fsum(a*b for a,b in zip(x,x[i:])) for i in range(1,6))
    t=total/sqrt(variance) if variance>0 else None
    best=sorted([p for r in legs for p in r['top3']],reverse=True)[:3]
    counts={f:sum(r[f] for r in legs) for f in ('attempts','posted','fills','closed','open','funding','fees','slippage','stress')}
    return dict(net=total,dd=dd,t=t,without3=total-fsum(best),positive=sum(r['net']>0 for r in legs),**counts)


def compact(rows):
    return {k:{f:v for f,v in r.items() if f!='curve'} for k,r in rows.items()}


def study(data):
    windows=[]
    paths={k:[] for k in (*RULES,'hold','passive','choice')}
    phases={}
    for i in range(4):
        start=END-(4-i)*30*D
        train,_=sample(data,start-120*D,start)
        choice=select(train)
        test,moods=sample(data,start,start+30*D)
        phases.update(moods)
        for k in paths:
            paths[k].append(test[choice if k=='choice' else k])
        windows.append(dict(train_from=stamp(start-120*D),start=stamp(start),end_exclusive=stamp(start+30*D),
                            choice=choice,train=compact(train),test=compact(test)))
    totals={k:summary(v) for k,v in paths.items()}
    for k,r in totals.items():
        r['screen']=bool(k in RULES and k!='maker' and r['closed']>=30 and r['t'] is not None
                         and r['t']>3 and r['net']>max(0,totals['hold']['net'],totals['passive']['net']) and r['dd']<totals['hold']['dd']
                         and min(r['stress'],r['without3'])>0)
    return dict(windows=windows,totals=totals,counts=dict(Counter(phases.values())),
                sources={c:data[c][2] for c in COINS}),phases


def render(doc):
    lines=['# V12.161–165 · Short im Walk-forward-Test','',
           'Binance USD-M · BTC, ICP und ETC zu gleichen Startanteilen. Vier getrennte 30-Tage-Tests '
           'mit je 1.000 USDT und vorherigen 120 Tagen zur Auswahl. Die Summe ist ohne Wiederanlage. '
           'Der Marktzeitraum ist aus früheren Untersuchungen bekannt. Das ist eine historische Simulation.',
           '', '| Variante | Netto | Doppelte Kosten | Ohne 3 | Max. DD % | Kosten | Funding | Fills / Signale | Positive Fenster | t |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,r in doc['totals'].items():
        t='–' if r['t'] is None else f"{r['t']:.2f}"
        fills='–' if not r['attempts'] else f"{r['fills']}/{r['attempts']}"
        lines.append(f"| {NAMES[k]} | {r['net']:+.2f} | {r['stress']:+.2f} | {r['without3']:+.2f} | "
                     f"{r['dd']:.2f} | {r['fees']+r['slippage']:.2f} | {r['funding']:+.2f} | {fills} | {r['positive']}/4 | {t} |")
    lines+=['','## Auswahl vor jedem Test','',
            'Mindestens 30 geschlossene Trades und positiv netto, bei doppelten Handelskosten sowie ohne drei größte '
            'geschlossene Gewinner. Höchstes Stress-Netto gewinnt. Von den Maker-Szenarien ist nur die strenge Ausführung zugelassen. '
            'Keine qualifizierte Variante bedeutet Pause. Jeder Test beginnt ohne Positionen. Offene Positionen werden '
            'mit Ausstiegsreserve bewertet. Ohne 3 verändert die übrigen Positionen nicht.', '',
            '| Von UTC | Bis exklusiv | Wahl | Netto | Kontrolle | Maker streng | Qualität | BTC-Phase | Ausstieg | Long halten |',
            '|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for w in doc['windows']:
        flag=' (Maker-Modell)' if w['choice'] in ('strict','combined') else ''
        values=' | '.join(f"{w['test'][k]['net']:+.2f}" for k in (w['choice'],'control','strict','quality','btc','exit','hold'))
        lines.append(f"| {w['start']} | {w['end_exclusive']} | {NAMES[w['choice']]}{flag} | {values} |")
    passed=[NAMES[k] for k,v in doc['totals'].items() if v['screen']]
    lines+=['','## Maker je Markt und Fenster','',
            'Aufträge, die verfallen, bleiben ohne Ertrag. Werte je Markt auf 1.000 USDT normiert. '
            'Differenzen enthalten auch spätere Änderungen der Positionsbelegung.',
            '', '| Start | Markt | Signale streng | Platziert | Ausgeführt | Netto streng | Netto Taker |',
            '|---|---|---:|---:|---:|---:|---:|']
    for w in doc['windows']:
        for c,r in w['test']['strict']['markets'].items():
            ref=w['test']['control']['markets'][c]['net']
            lines.append(f"| {w['start']} | {c} | {r['attempts']} | {r['posted']} | {r['fills']} | {r['net']:+.2f} | {ref:+.2f} |")
    lines+=['','## Gegenprüfung','',
            'Acht vorab festgelegte Signal- und Ausführungsvarianten plus zwei Haltevergleiche und Auswahl mit Pause. '
            'Gebühren sind Modellannahmen. Alle Kontrollen werden je Fenster gegen V12.159 abgeglichen.',
            'Rechnerische Vorauswahl · '+(', '.join(passed) or 'keine Variante')+'. '
            'Zusätzlich zu den Auswahlkriterien sind t > 3 auf täglichen Nettoänderungen mit Newey-West-Korrektur '
            '(5 Verzögerungen), mehr Netto als beide Haltevarianten sowie kleinerer Rückgang als beim Long-Halten erforderlich. '
            'Explorativ, keine Korrektur für frühere Versuche und keine automatische Freigabe.',
            '', '## Regeln und Grenzen','',
            '- Gebühren und Slippage je Taker-Seite 5 + 3 Basispunkte. Maker-Einstieg 2 + 0. Funding zum '
            'Eröffnungskurs mit historischer Rate. Halten bildet Long- und Short-Perpetuals mit 8 Basispunkten je Seite ab.',
            '- Maker-Limit 5 Basispunkte über dem letzten Schluss, oberhalb der Eröffnung und unter dem Stopp. '
            'Erstes 15-Minuten-Hoch muss das Limit überschreiten, streng um weitere 5 Basispunkte. '
            'Stopptreffer nach Überschreitung zählen auch im strengen Szenario. Keine Messung realer Warteschlangen, '
            'Teilfüllungen oder Tickgrößen. Ausführungsquoten sind Modellwerte.',
            '- Qualität verlangt eine rote Stunde mit Schluss im unteren Drittel und Volumen mindestens auf Höhe '
            'des Medians der 24 vorangegangenen Stunden.',
            '- BTC-Filter für ICP und ETC. Zwei aufeinanderfolgende Messungen bestätigen jede Phase. '
            'Zugelassen sind freier Fall (6 h höchstens −4 %) oder ruhiger Abwärtstrend (24 h höchstens −1 %, '
            'realisierte Volatilität unter 4 %). BTC selbst bleibt beim Phasenfilter unverändert.',
            '- Ab einem Nettogewinn in Höhe des Anfangsrisikos zieht die Ausstiegsvariante den Stopp mit vier '
            'statt drei ATR(22) nach. Der bestehende Stopp bleibt Untergrenze für den Schutz.',
            '', '[Alle Versuche und Quellen](report.json) · [BTC-Phasen je Stunde](moods.csv)','']
    return '\n'.join(lines)


if __name__=='__main__':
    data=panel.load()
    doc,phases=study(data)
    out=Path('result')
    (out/'report.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
    (out/'Dashboard.md').write_text(render(doc))
    with (out/'moods.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['utc_ms','phase'])
        writer.writerows(sorted(phases.items()))
    print('Net',[(k,round(v['net'],2)) for k,v in doc['totals'].items()])

"""Public inputs only. No account, trading credentials or order submission."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
import os
import json
import time
from math import fsum
import pairs,flow,depth,candidate

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab170'))
import nightly
from hunter import signals,DAY

LABELS=dict(momentum='Relative Stärke',claude='Claude',codex='Codex')
MARKETS=('BTC','ETH','SOL')


def okx(coin,end):
    for attempt in range(2):
        try:
            b,r,_,h=nightly._load(coin+'-USDT-SWAP',end-56*DAY,end)
            if any(x['volume']<=0 for x in b):
                raise ValueError('zero volume')
            return (b,r),dict(hours=h,bars=len(b),funding=len(r),sha256=sha256(json.dumps([b,r],sort_keys=True).encode()).hexdigest())
        except (ValueError,OSError):
            if attempt:
                raise
            time.sleep(2)


def accepts(row,side,mode):
    if mode=='all':
        return True
    b,u,o=(row[k] for k in ('bid_share','buy_share','oi_change'))
    if u is None:
        return False
    if mode=='buy_control':
        return True
    active=side*(u-.5)>=.049999999
    if mode=='buy':
        return active
    if b is None or o is None:
        return False
    if mode=='control':
        return True
    return active and side*(b-.5)>0 and (mode=='book' or o>0)


def volume(panel,inputs,start,end):
    out={}
    journal={}
    for mode in ('all','buy_control','buy','control','book','oi'):
        trades=[]
        selected=0
        for coin in MARKETS:
            raw=signals('volume',coin,panel,start,end)
            hits={t:s for t,s in raw.items() if accepts(inputs[coin][t],s,mode)}
            selected+=len(hits)
            rows,_=nightly.simulate(coin,*panel[coin],hits,start,end,1000/3)
            trades.extend(rows)
        journal[mode]=trades
        out[mode]=dict(signals=selected,**pairs.summary(trades))
    return out,journal


def compare(panel,inputs,end):
    doc={}
    trades={}
    for name,cut in [('prior',end-24*DAY),('test',end)]:
        doc[name]={}
        trades[name]={}
        for rule in LABELS:
            for gate in (False,True):
                key=rule+('_gate' if gate else '')
                doc[name][key],trades[name][key]=pairs.evaluate(panel,cut-24*DAY,cut,rule,gate)
    doc['volume'],trades['volume']=volume(panel,inputs,end-24*DAY,end)
    return doc,trades


def render(doc):
    end=doc['end']
    lines=['# Meridian V12.171–175 · Paarvergleich und Marktdaten','',
           f"Historische OKX-Simulation · {nightly.date(end-24*DAY)} bis {nightly.date(end)} exklusiv, "
           f"Vergleich ab {nightly.date(end-48*DAY)}. UTC, je 1.000 USDT, getrennte Konten.",
           '', '## V12.172, 174 und 175 · ETH/BTC und SOL/BTC', '',
           '| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,r in doc['test'].items():
        name=LABELS[k.split('_')[0]]+(' + Hürde' if '_' in k else '')
        lines.append(f"| {name} | {doc['prior'][k]['net']:+.2f} | {r['count']} | {r['blocked']} | "
                     f"{r['gross']:+.2f} | {r['cost']:.2f} | {r['funding']:+.2f} | {r['net']:+.2f} | "
                     f"{r['stress']:+.2f} | {r['without3']:+.2f} | {r['dd']:.2f} |")
    lines+=['','Je 500 USDT pro Paar. Bei Einstieg maximal 125 USDT je Seite, gleicher Nominalwert, keine Beta-Absicherung. '
            'Nächste Viertelstunden-Eröffnung, beide Seiten nach 4 h zur Eröffnung schließen. Kein Einstieg ohne vollständigen Ausstieg im Fenster. '
            'Je Ausführung 5 bp Gebühr und 3 bp Slippage. Funding mit historischen Sätzen zum Eröffnungskurs. '
            'Stress verdoppelt Handelskosten. Ohne 3 entfernt bis zu drei größte Nettogewinner bei identischen Mengen.',
            '', '- Relative Stärke wie V12.170 mit gegenläufigem BTC-Bein.',
            '- Claude · Umkehr des logarithmischen Kursverhältnisses nach 4 h Bewegung von mindestens 40 bp '
            'und zwei Vierstunden-Standardabweichungen (4 × Stichprobenstreuung der 95 Viertelstundenänderungen). '
            'Letzte Änderung gegen den Schub.',
            '- Codex · '+candidate.RULE,
            '- Hürde · Ein Viertel der absoluten 4-h-Logbewegung muss vier Ausführungen zu je 8 bp und '
            'die nachteiligen Fundingraten der vorigen vier Stunden übersteigen. Szenario, keine Gewinnprognose.',
            '', '## V12.173 · Volumenausbruch', '',depth.RULE,
            'OKX wie V12.170 mit 1,5 % Stopp und vier Stunden Höchstdauer. '
            'Kauf- bzw. Verkaufsanteil mindestens 55 %, Buchmehrheit in Signalrichtung, optional steigendes OI. '
            'Die Kontrollen nutzen nur Signale mit den jeweils erforderlichen Daten.', '',
            '| Variante | Signale | Trades | Kosten | Netto | Stress | Ohne 3 |','|---|---:|---:|---:|---:|---:|---:|']
    for k,label in dict(all='Alle',buy_control='Kontrolle Umsatz',buy='Taker-Richtung',control='Kontrolle Buch und OI',book='Taker + Buch',oi='Taker + Buch + OI').items():
        r=doc['volume'][k]
        values=f"{r['cost']:.2f} | {r['net']:+.2f} | {r['stress']:+.2f} | {r['without3']:+.2f}" if r['count'] else '– | – | – | –'
        lines.append(f"| {label} | {r['signals']} | {r['count']} | {values} |")
    lines+=['','## V12.171 · Öffentliche OKX-Stichprobe', '']
    live=doc['flow']
    liq=live['liquidations']
    lines.append(f"Start {time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime(live['started']/1000))} · Liquidationen {liq['status']} · BTC/ETH/SOL {liq['count']} · andere {liq['other_count']}. "
                 'Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.')
    lines.append(f"Bybit separat · {live['bybit']['status']} · BTC/ETH/SOL {live['bybit']['count']}. "
                 'Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.')
    lines+=['','| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |',
            '|---|---:|---:|---:|---|']
    for c,r in live['markets'].items():
        x=doc['archives'][c]
        cv=x['coverage']
        value=f"{r['oi_usd']:.0f} | {r['bid_fraction']*100:.1f} | {r['buy_fraction']*100:.1f}" if r['status']=='ok' else '– | – | –'
        lines.append(f"| {c} | {value} | {cv['bid_share']} / {cv['buy_share']} / {cv['oi_change']} von je {x['expected']} |")
    lines+=['','[Prüfdaten](report.json) · [Einzeltrades](trades.json) · '
            f"[Lauf](https://github.com/Achi1984/meridian/actions/runs/{doc['run']})",'']
    return '\n'.join(lines)


if __name__=='__main__':
    now=flow.now()
    end=(now//DAY-1)*DAY
    panel,ok,inputs,archives={},{},{},{}
    with ThreadPoolExecutor(5) as pool:
        live=pool.submit(flow.capture)
        tasks={c:pool.submit(okx,c,end) for c in MARKETS}
        for c in MARKETS:
            inputs[c],archives[c]=depth.load(c,end-24*DAY,end)
            print('Coverage',c,archives[c]['coverage'],list(archives[c]['errors'].items())[:2],flush=True)
        for c in MARKETS:
            panel[c],ok[c]=tasks[c].result()
        snap=live.result()
    print('Sample',snap['bybit']['status'],snap['bybit']['count'],snap['liquidations']['status'],snap['liquidations'].get('errors'),snap['liquidations']['count'],{c:r['status'] for c,r in snap['markets'].items()})
    doc,trades=compare(panel,inputs,end)
    doc.update(end=end,created=now,run=os.environ['GITHUB_RUN_ID'],commit=os.environ['GITHUB_SHA'],
               flow=snap,okx=ok,archives=archives)
    out=Path('result')
    for key,data in [('report',doc),('trades',trades)]:
        (out/(key+'.json')).write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    (out/'Dashboard.md').write_text(render(doc))
    print('Net',[(k,round(v['net'],2)) for k,v in doc['test'].items()])

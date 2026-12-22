"""Public observations, isolated paper journals. Only completed intervals."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import sys
import time
from paper import init,step,totals,BAR,MIN,COINS
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'v12')]
from lab175 import flow
import transfer

DAY=96*BAR
ACCOUNTS=('volume','cascade')


def stamp(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def cascade(coin,liq,bybit):
    # At least two distinct timestamps for the same liquidation direction on
    # one venue within 50 s. OKX uses order side, Bybit position side.
    votes=set()
    for channel,symbol,key,positive in [(liq,coin+'-USDT-SWAP','side','sell'),
                                       (bybit,coin+'USDT','position','long')]:
        if channel['status']!='ok':
            continue
        valid=('sell','buy') if key=='side' else ('long','short')
        if any(e.get(key) not in valid for e in channel['events'] if e['symbol']==symbol):
            return 0
        for sign in (1,-1):
            times=sorted({e['ts'] for e in channel['events'] if e['symbol']==symbol and
                          (e[key]==positive)==(sign==1)})
            if any(y-x<=50000 for x,y in zip(times,times[1:])):
                votes.add(sign)
    return next(iter(votes)) if len(votes)==1 else 0


def conditions(prev,snap,falling=False):
    flags={1:False,-1:False}
    if not prev or prev.get('status')!='ok' or snap.get('status')!='ok':
        return flags
    dt=snap['oi_ts']-prev['oi_ts']
    if not 5*MIN<=dt<=25*MIN:
        return flags
    change=snap['oi_contracts']/prev['oi_contracts']-1
    for side in flags:
        flags[side]=bool((change<0 if falling else change>0) and
                         side*(snap['buy_fraction']-.5)>=.049999999 and
                         side*(snap['bid_fraction']-.5)>0)
    return flags


def data(state,coin,end):
    symbol=coin+'-USDT-SWAP'
    first=(end//DAY-2)*DAY
    minutes={}
    for key in ACCOUNTS:
        m=state[key]['markets'][coin]
        p=m['position']
        if not p:
            continue
        first=min(first,m['last']//DAY*DAY)
        if p['signal']==m['last'] and end>m['last']:
            lo=p['at']//MIN*MIN
            hi=p['signal']+BAR
            rows=transfer._get(symbol,'market/history-candles',bar='1m',after=hi,limit=20)
            minutes[key]=sorted([dict(time=int(r[0]),open=float(r[1]),high=float(r[2]),low=float(r[3]),close=float(r[4]))
                                 for r in rows if lo<=int(r[0])<hi and r[8]=='1'],key=lambda x:x['time'])
    b,r,_,_=transfer._load(symbol,first,end)
    if transfer._interval(r,first,end) not in (1,2,4,8):
        raise ValueError('funding gap')
    return b,r,minutes


def launch(now):
    return dict(schema=1,volume=init(now),cascade=init(now),previous={},runs=0)


def process(state):
    end=flow.now()//BAR*BAR
    with ThreadPoolExecutor(4) as pool:
        jobs={c:pool.submit(data,state,c,end) for c in COINS}
        snap=flow.capture()
    now=flow.now()
    errors={}
    votes={}
    for c,job in jobs.items():
        try:
            bars,rates,minutes=job.result()
            s=snap['markets'][c]
            previous=state['previous'].get(c)
            vote=cascade(c,snap['liquidations'],snap['bybit'])
            votes[c]=vote
            new={}
            for key in ACCOUNTS:
                shadow=key=='cascade'
                flags=conditions(previous,s,shadow)
                try:
                    new[key]=step(state[key],c,bars,rates,s,flags,now,
                                  entry_minutes=minutes.get(key),cascade_side=vote if shadow else None)
                except ValueError as exc:
                    errors[c]='ALARM '+key+' · Verlauf prüfen · '+str(exc)[:80]
            state.update(new)
            if s.get('status')=='ok':
                if not previous or s['oi_ts']//BAR>previous['oi_ts']//BAR:
                    state['previous'][c]=s
            else:
                errors[c]='snapshot unavailable'
        except Exception as exc:
            errors[c]=type(exc).__name__+' '+str(exc)[:150]
    if not state['runs'] and len(errors)==len(COINS):
        raise ValueError('no usable public market '+str(errors))
    state.update(run=os.environ['GITHUB_RUN_ID'],updated=now,runs=state['runs']+1,
                 errors=errors,votes=votes,latest=snap,cutoff=end,
                 totals={k:totals(state[k]) for k in ACCOUNTS})
    return state


def render(state):
    lines=['# Meridian · Volumen und Open Interest','',
           f"Papierstart {stamp(state['volume']['created'])} · Stand {stamp(state['updated'])} · Lauf {state['runs']}.",
           '', '| Konto | Start | Wert | Netto | Realisiert | Stress | Kosten | Funding | Offen | Zu |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,name in [('volume','V12.176 Paper'),('cascade','V12.180 Schattenvergleich')]:
        r=state['totals'][k]
        lines.append(f"| {name} | 1000 | {r['equity']:.2f} | {r['net']:+.2f} | {r['realized']:+.2f} | {r['stress']:+.2f} | {r['costs']:.2f} | {r['funding']:+.2f} | {r['open']} | {r['closed']} |")
    lines+=['','Getrennte Ergebnisse in USDT. Keine Addition. Offene Positionen enthalten eine Ausstiegsreserve. '
            'Bei Datenfehlern gilt der letzte bestätigte Stand.','',
            '| Markt | Letzte Kerzengrenze | Volumen | Signale | Gesperrt | Verpasst | Kaskade |','|---|---|---|---:|---:|---:|---|']
    for c,m in state['volume']['markets'].items():
        note=state['errors'].get(c,m['note'])
        lines.append(f"| {c} | {stamp(m['last']) if m['last'] else '–'} | {note} | {m['signals']} | {m['blocked']} | {m['skipped']} | {state['cascade']['markets'][c]['note']} |")
    live=state['latest']
    lines+=['',f"Liquidationsstichproben · OKX {live['liquidations']['status']} · Bybit {live['bybit']['status']}. "
            'Jeweils etwa 50 Sekunden je Lauf. Ausfälle zählen nicht als Nullmessung.',
            '', 'OKX USDT-Swaps zu je einem Drittel, je Einstieg maximal 25 % des Startanteils. '
            '6-Stunden-Ausbruch und mindestens doppeltes Medianvolumen der vorigen 24 Stunden. '
            'Aktueller OKX-Takeranteil mindestens 55 % in Signalrichtung, Mehrheit auf derselben Buchseite '
            '(20 Ebenen), steigendes OI in Kontrakten gegenüber der letzten Messung (Abstand 5–25 Minuten). '
            'Die historische V12.173 nutzte dagegen Binance-Archivdaten. Kein Einstieg nach mehr als zehn Minuten Verspätung.',
            '', 'Kaskadenvergleich · mindestens zwei gleichgerichtete Liquidationszeitpunkte an einer Börse '
            'in 50 Sekunden. Gegenbewegung bei sinkendem OI und bestätigtem Taker- und Buchanteil. '
            'Widersprüchliche Richtungen sperren den Einstieg.',
            '', 'Die Stoppkosten sind Modellwerte. Größere Slippage ist möglich. '
            'Bei fehlenden Minuten bleibt die Bewertung bis zur vollständigen Nachlieferung auf dem letzten Stand.',
            '', 'Einstieg zum beobachteten Geld- oder Briefkurs, 5 bp Gebühr und 3 bp Slippage je Seite, '
            'realisierte Fundingraten zum Kerzenbeginn, Stress mit doppelten Handelskosten. '
            'Stopp 1,5 % mit ungünstigem Eröffnungssprung, Ausstieg zum Ende der 16. Viertelstunde. '
            'Die angebrochene Einstiegsminute kann den Stopp konservativ bis zu 60 Sekunden zu früh auslösen.',
            '', '[Konten und Journal](state.json) · '+f"[GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/{state['run']})",'']
    return '\n'.join(lines)


if __name__=='__main__':
    checkpoint=Path('ledger/state.json')
    if checkpoint.exists():
        state=json.loads(checkpoint.read_bytes())
        if state['schema']!=1 or any(state['totals'][k]!=totals(state[k]) for k in ACCOUNTS):
            raise ValueError('invalid ledger')
    else:
        if Path('ledger/Dashboard.md').exists():
            raise ValueError('missing ledger')
        state=launch(flow.now())
    result=process(state)
    out=Path('result')
    (out/'state.json').write_text(json.dumps(result,allow_nan=False,indent=2,ensure_ascii=False)+'\n')
    (out/'Dashboard.md').write_text(render(result))
    print('Paper',result['totals'],result['errors'],result['votes'])

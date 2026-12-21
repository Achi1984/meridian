"""V12.149. Read-only funding reconstruction for closed BTC trades.

The original step() books an hourly payment before testing a stop and skips
the entry hour. Apply that convention to the original sizes, never re-size a
later trade. Authenticated account payments are outside this paper model.
"""
from http.client import HTTPException
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from winners140 import legacy

HOUR = 3600000
INTERVAL = 8*HOUR
SYMBOL = 'BTC-USDT-SWAP'
FEE = .0005
SLIP = .0003
MODES = ('compound','fixed')
ERRORS = (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,OSError,HTTPException)
check = legacy.require


def fetch(endpoint, **params):
    url='https://www.okx.com/api/v5/'+endpoint+'?'+urlencode(dict(instId=SYMBOL,**params))
    with urlopen(Request(url,headers={'User-Agent':'Meridian-149/1'}),timeout=10) as response:
        payload=json.loads(response.read(1_000_000))
    check(payload['code']=='0' and isinstance(payload['data'],list) and payload['data'])
    return payload['data']


def bounds(t):
    first,last=t['entryBar'],t['exitBar']
    check(first%HOUR==last%HOUR==0 and 0<=last-first<96*HOUR)
    return first//INTERVAL*INTERVAL,(last//INTERVAL+1)*INTERVAL


def acquire(t, now):
    lo,hi=bounds(t)
    check(hi+HOUR<=now)
    rates=fetch('public/funding-rate-history',after=hi+1,limit=100)
    grid=[]
    for r in rates:
        stamp=int(r['fundingTime'])
        check(r['instId']==SYMBOL and stamp<=hi)
        if stamp>=lo:
            grid.append([stamp,float(r['realizedRate'])])
    bars=fetch('market/history-candles',bar='1H',after=t['exitBar']+1,limit=100)
    opens=[]
    for b in bars:
        stamp=int(b[0])
        check(stamp<=t['exitBar'])
        if stamp>=t['entryBar']:
            check(b[-1]=='1')
            opens.append([stamp,float(b[1])])
    return dict(instrument=SYMBOL, observed=now, rates=grid[::-1], opens=opens[::-1])


def reconcile(t, sign, proof, now):
    lo,hi=bounds(t)
    check(proof['instrument']==SYMBOL and hi+HOUR<=proof['observed']<=now)
    rates,opens=proof['rates'],proof['opens']
    check([k for k,_ in rates]==list(range(lo,hi+1,INTERVAL)))
    check([k for k,_ in opens]==list(range(t['entryBar'],t['exitBar']+HOUR,HOUR)))
    check(all(legacy.audit.number(v) and abs(v)<1 for _,v in rates))
    check(all(legacy.audit.number(v) and v>0 for _,v in opens))
    prices=dict(opens)
    legacy.same(prices[t['entryBar']]*(1+sign*SLIP),t['entry'])
    gaps=t['unverifiedFundingHours']
    check(isinstance(gaps,list) and gaps and len(set(gaps))==len(gaps)
          and all(type(h) is int and h in prices and h>t['entryBar'] for h in gaps))
    payments={k:-sign*prices[k]*r for k,r in rates if t['entryBar']<k<=t['exitBar']}
    corrections={}
    for mode in MODES:
        qty=t['fees'][mode]/(FEE*(t['entry']+t['exit']))
        known=qty*math.fsum(v for k,v in payments.items() if k not in gaps)
        legacy.same(known,t['funding'][mode])
        corrections[mode]=qty*math.fsum(payments.values())-known
    return dict(gaps=gaps, due_in_gaps=sorted(set(payments)&set(gaps)),
                corrections=corrections, evidence=proof)


def analyze(receipt,now_ms,previous=None):
    """Reuse only a previously validated public bracket, rechecking it each run."""
    result=dict(status='invalid',rows=[],repairs={},unresolved=[],open_gaps={})
    try:
        raw=receipt['raw']
        check(isinstance(raw,str) and len(raw.encode())<=2_000_000
              and legacy.audit.blob_sha(raw)==receipt['blob_sha'])
        data=legacy.audit.decode(raw)
        check(legacy.audit.integer(data['asOf'],1) and data['asOf']<=now_ms)
        for side in ('Short','Long'):
            for mode in MODES:
                legacy.btc(data,side+'-'+mode,data['asOf'])
    except ERRORS:
        return result
    result.update(source_blob_sha=receipt['blob_sha'],asof=data['asOf'])
    cached=(previous or {}).get('repairs',{})
    # Retain queue order across runs. Newly observed gaps join at the back.
    pending={}
    for side in ('Short','Long'):
        for trade in data['bots'][side]['trades']:
            if not trade.get('unverifiedFundingHours'):
                continue
            key=f"{side}-{trade['entryBar']}-{trade['exitBar']}"
            if key not in cached:
                pending[key]=trade
    queue=list(dict.fromkeys([k for k in (previous or {}).get('retry_queue',[]) if k in pending]+list(pending)))
    attempts=set(queue[:5])
    for side,sign in [('Short',-1),('Long',1)]:
        bot=data['bots'][side]
        pos=bot['position']
        result['open_gaps'][side]=pos.get('unverifiedFundingHours') if pos else []
        trades=bot['trades']
        adjustments={m:[] for m in MODES}
        unresolved=0
        for t in trades:
            if t.get('unverifiedFundingHours')==[]:
                continue
            key=f"{side}-{t['entryBar']}-{t['exitBar']}"
            try:
                proof=cached.get(key,{}).get('evidence')
                if proof is None:
                    check(key in attempts)
                    proof=acquire(t,now_ms)
                item=reconcile(t,sign,proof,now_ms)
            except ERRORS:
                result['unresolved'].append(key)
                unresolved+=1
                continue
            result['repairs'][key]=item
            for m in MODES:
                adjustments[m].append(item['corrections'][m])
        for mode in MODES:
            verified=[t for t in trades if t.get('unverifiedFundingHours')==[]]
            subset=math.fsum(t['net'][mode] for t in verified) if verified else None
            archived=math.fsum(t['net'][mode] for t in trades)
            delta=math.fsum(adjustments[mode]) if not unresolved else None
            repaired=archived+delta if trades and delta is not None else None
            fees=math.fsum(t['fees'][mode] for t in trades)
            result['rows'].append(dict(side=side, mode=mode, closed=len(trades), covered=len(verified),
                journal_subset=subset, booked_unchecked=archived, funding_adjustment=delta,
                repaired_net=repaired, doubled_fee_net=repaired-fees if repaired is not None else None))
    result['retry_queue']=[k for k in queue[5:]+queue[:5] if k not in result['repairs']]
    result['status']='incomplete' if result['unresolved'] else 'reconciled'
    return result


def render(data):
    lines=['## V12.149 · BTC-Funding der abgeschlossenen Trades','']
    if data['status']=='invalid':
        return '\n'.join(lines+['BTC-Journal fehlt oder ist nicht prüfbar.'])
    def fmt(x):
        return '–' if x is None else f'{x:+.4f}'.replace('.',',')
    lines+=['| Variante | Belegt / Zu | Belegte Teilmenge | Gebucht¹ | Δ Funding | Neu berechnet | 2× Gebühren |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for r in data['rows']:
        values=' | '.join(fmt(r[k]) for k in ('journal_subset','booked_unchecked','funding_adjustment',
                                              'repaired_net','doubled_fee_net'))
        lines.append(f"| {r['side']} {r['mode']} | {r['covered']} / {r['closed']} | {values} |")
    items=list(data['repairs'].values())
    lines+=['',f"Nachgeprüfte Lückenstunden {sum(len(i['gaps']) for i in items)} · "
            f"davon Abrechnungstermine {sum(len(i['due_in_gaps']) for i in items)} · "
            f"ungeklärte Abschlüsse {len(data['unresolved'])}.",'',
            '¹ Buchwerte in USDT einschließlich ursprünglich ungeklärter Stunden. '
            'Nachrechnung nur bei lückenloser öffentlicher 8h-Abrechnungsreihe um den betroffenen Trade. '
            'Wie im Papiermodell gilt der Stunden-Eröffnungskurs. Größen und Slippage bleiben unverändert. '
            'Offene Positionen sind ausgenommen. Das Originaljournal bleibt unverändert.']
    return '\n'.join(lines)

"""Reconstruct the last day of idle reversal signals, never place orders."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
import time

from accounts import audit, report
from reversal240.paper import BAR, DAY, signal, fingerprint, digest

COINS=('ALGO','ICP','ENA','LTC','ETC')
GATES=('Anstieg unter 2 %','keine rote Kerze','Rücklauf unter 0,5 %','Volumen unter 1,5×','Signal')


def classify(bars,i):
    b=bars[i-1]
    passed=(b['high']>=1.02*bars[i-4]['open'], b['close']<b['open'],
            b['close']<=.995*b['high'], b['volume']>=1.5*median(x['volume'] for x in bars[i-97:i-1]))
    if all(passed)!=signal(bars,i):
        raise ValueError('signal mismatch')
    return next((GATES[j] for j,ok in enumerate(passed) if not ok),GATES[-1])


def inspect(state, markets, cache):
    end=state['observed_until']
    first=max(state['start'],end-DAY)
    if first>=end or end!=state['next'] or first%BAR or end%BAR:
        raise ValueError('window')
    counts=Counter()
    for coin in markets:
        bars,rates=cache[coin]
        i=(first-bars[0]['time'])//BAR
        stop=(end-bars[0]['time'])//BAR
        if not 97<=i<stop<=len(bars) or bars[stop-1]['time']!=end-BAR:
            raise ValueError('coverage')
        tail=bars[stop-97:stop]
        target=state['tail'] if len(markets)==1 else state['tail'][coin]
        if target not in (digest(tail),fingerprint(tail,rates)):
            raise ValueError('tail mismatch')
        counts.update(classify(bars,j) for j in range(i,stop))
    return dict(first=first,until=end,counts=dict(counts),windows=sum(counts.values()))


def replay(bundle,now,load):
    jobs={}
    bounds={}
    for row in report(bundle,now)['accounts']:
        if (row['health']!='fresh' or row['family'] not in ('single','basket')
                or row['open'] or row['closed']):
            continue
        b=row['branch']
        state=audit.decode(bundle[b]['raw'])
        coins=COINS if row['family']=='basket' else (state['market'].split('-')[0],)
        jobs[b]=(state,coins)
        end=state['observed_until']
        for c in coins:
            if c in COINS:
                bounds[c]=max(end,bounds.get(c,0))
    cache={}
    for c,end in bounds.items():
        first=(end-DAY-97*BAR-4*BAR)//DAY*DAY
        try:
            bars,rates,_,_=load(c+'-USDT-SWAP',first,end)
            cache[c]=(bars,rates)
        except (ValueError,OSError,KeyError,IndexError,TypeError):
            continue
    output={}
    for branch,args in jobs.items():
        try:
            output[branch]=inspect(*args,cache)
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):
            continue
    return output


def attach(activity,checks):
    for row in activity['rows']:
        check=checks.get(row['branch'])
        if not check or row['entries']!=0 or row['health']!='fresh':
            continue
        counts=check['counts']
        row['replay']=check
        row.update(reason='reconstructed',detail=f"{check['windows']} Marktfenster · "+
                   ' · '.join(f'{counts[k]} × {k}' for k in GATES if counts.get(k)))
    activity['reconstructed']=sum('replay' in r for r in activity['rows'])
    activity['unknown_cause']=sum(r['reason'] in ('unknown','universe','gap') for r in activity['rows'])


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v12'))
    from transfer import _load
    inputs=json.loads(Path('inputs.json').read_bytes())['bundle']
    inputs.pop('v12-market126',None)
    result=replay(inputs,time.time_ns()//1000000,_load)
    Path('windows.json').write_text(json.dumps(result))
    print('Reconstructed accounts:',len(result))

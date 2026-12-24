"""Read-only paper attribution, protocol #2408. Amounts in USDT."""
from collections import Counter
import json
from pathlib import Path
from independent1410.reference import reconcile

CUTOFF = 1798761600000


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def equal(x, y):
    check(abs(x-y) < 1e-6, 'ledger mismatch')


def analyze(s, events):
    end = s['observed_until']
    check(s['live'] is False and 0 < s['start'] <= end < CUTOFF, 'scope')
    maker = s['mode'] == 'maker'
    trades, pairs, seen = [], [], set()
    for e in events:
        for field in ('at','exit_time','through','until','signal'):
            if field in e:
                check(0 < e[field] < CUTOFF and e[field] <= end, field)
        if e['action'] != 'exit':
            continue
        p = e['position'] if maker else e
        at = p['at']
        coin = e['coin'] if maker else s['market'].split('-')[0]
        check((coin,at) not in seen and s['start'] <= at, 'entry')
        seen.add((coin,at))
        t = e['at'] if maker else e['exit_time']
        check(at < t and t == (p['signal'] if maker else at)+60000*s.get('minutes',60),'hold')
        price = p['mark'] if maker else e['price']
        gross = p['qty']*(price-p['entry'])
        fee = e['cost'] if maker else e['entry_fee']+e['exit_fee']
        equal(fee,p['qty']*(price*.0007+p['entry']*(.0002 if maker else .0007)))
        equal(gross-fee-p['funding'],e['net'])
        trades.append(dict(coin=coin,at=at,exit=t,gross=gross,fee=fee,funding=p['funding'],
                           net=e['net'],per1000=e['net']*1000/(p['entry']*p['qty']),
                           selected=e.get('selected')))
        for source in ('paired','alternatives','shadow'):
            variants=e.get(source)
            if not variants:
                continue
            # Legacy shadow uses fixed 1000 USDT, even after losses.
            scale=p['entry']*p['qty']/1000 if source=='shadow' else 1.
            equal(variants['fixed']['net']*scale,e['net'])
            trades[-1].setdefault('delta',{})[source]={
                k:v['net']*scale-e['net'] for k,v in variants.items() if v is not None}
    trades.sort(key=lambda x:x['at'])
    check(len(trades)==s['closed'],'missing exits')
    matched=set()
    for e in events:
        if e['action']=='comparison' and e.get('paired'):
            check(e['at'] not in matched,'duplicate comparison')
            matched.add(e['at'])
            ref=[x for x in trades if x['at']==e['at']]
            check(len(ref)==1 and e['through']==e['at']+86400000,'unmatched')
            equal(ref[0]['net'],e['paired']['480']['net'])
            pairs.append(dict(at=e['at'],**{k:v['net'] for k,v in e['paired'].items()}))
    pos=list(s['positions'].values()) if maker else ([s['position']] if s['position'] else [])
    opened=0.
    for p in pos:
        check(s['start']<=p['at']<=end,'open')
        mark=p['mark'] if maker else s['mark']
        entry_cost=p['amount']*.0002 if maker else p['entry_fee']
        opened+=p['qty']*(mark*(1-.0007)-p['entry'])-entry_cost-p['funding']
    totals={k:sum(x[k] for x in trades) for k in ('gross','fee','funding','net')}
    net=totals['net']
    equal(net,s['realized' if maker else 'net'])
    equal(reconcile(s['initial'],s['equity'],net,opened),0)
    if maker:
        equal(s['cost'],totals['fee']+sum(p['amount']*.0002 for p in pos))
        equal(s['funding'],totals['funding']+sum(p['funding'] for p in pos))
    return dict(**totals,open_net=opened,all_net=net+opened,n=len(trades),end=end,
                wins=sum(x['net']>0 for x in trades),double_fees=net-totals['fee'],
                without_best=net-max([0]+[x['net'] for x in trades]),
                trades=trades,pairs=sorted(pairs,key=lambda x:x['at']),
                blocks=Counter(x['reason'] for x in events if x['action']=='blocked'))


def read(d):
    state=json.loads((d/'state.json').read_text())
    check(state['observed_until']<CUTOFF,'reserved')
    events=[e for f in sorted((d/'events').glob('*.json')) for e in json.loads(f.read_text())]
    return dict(revision=(d/'revision').read_text().strip(),**analyze(state,events))


def common(accounts, names):
    # Same entry timestamps only. Rescale to 1,000 USDT, linear fills assumed.
    values={k:{x['at']:x['per1000'] for x in accounts[k]['trades']} for k in names}
    times=sorted(set.intersection(*(set(v) for v in values.values())))
    return dict(times=times,per1000={k:sum(v[t] for t in times) if times else None
                                     for k,v in values.items()})


if __name__=='__main__':
    import sys
    results={d.name:read(d) for d in sorted(Path(sys.argv[1]).iterdir()) if d.is_dir()}
    pairs=[common(results,['algo-paper','algo-120','algo-240'])]
    pairs.extend(common(results,[k+'-240',k+'-480']) for k in ('algo','ena','etc','icp','ltc'))
    print(json.dumps(dict(accounts=results,common=pairs),allow_nan=False,indent=2))

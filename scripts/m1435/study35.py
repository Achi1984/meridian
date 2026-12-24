"""M14.31/32/34/35. Isolated portfolio attribution, #2423."""
from inputs35 import months,cache,combine,Replay,write,COINS
from datetime import datetime,timezone
from pathlib import Path
import sys
from check1435.reference import decompose


def select(rule,entries,shorts):
    if rule=='mixed':
        return combine(entries,shorts)
    if rule=='base':
        return dict.fromkeys(entries,True)
    if rule=='veto':
        return {k:True for k,x in entries.items() if not x['conflict']}
    if rule=='half':
        return {k:not x['conflict'] for k,x in entries.items()}
    raise ValueError('unknown variant')


def breakdown(a,b):
    removed=a.keys()-b.keys()
    added=b.keys()-a.keys()
    shared=a.keys() & b.keys()
    effects=dict(removed=-sum(a[k] for k in sorted(removed)),added=sum(b[k] for k in sorted(added)),
                 resized=sum(b[k]-a[k] for k in sorted(shared)))
    effects['delta']=sum(effects.values())
    ref=decompose(a,b)
    if any(abs(ref[k]-v)>1e-6 for k,v in effects.items()):
        raise ValueError('attribution')
    return dict(n_removed=len(removed),n_added=len(added),shared=len(shared),
                **{k:round(v,2) for k,v in effects.items()})


def run(root):
    policies={'base':'long','veto':'long','half':'scaled_long','mixed':'switch'}
    accounts={(k,bp):Replay(rule,bp) for k,rule in policies.items() for bp in (7,14)}
    pnl={key:{} for key in accounts}
    data=[]
    status={}
    for start,b,r,entries,short in months(root):
        for i in range(97,len(b[COINS[0]])):
            signals=entries.get(i,{})
            data.extend(signals.values())
            for key,acct in accounts.items():
                k,bp=key
                orders=select(k,signals,short.get(i,set()))
                if not acct.open and not orders and not signals:
                    continue
                acct.step(start,i,b,r,orders)
                # Reconstruct the book just before each alphabetically processed order.
                occupied={c for c,p in acct.open.items() if p[0]!=i}
                available=acct.cash+sum(p[1]*(1+acct.fee) for p in acct.open.values() if p[0]==i)
                for c in sorted(set(orders)|set(signals)):
                    x=signals.get(c)
                    pos=acct.open.get(c)
                    if c not in orders:
                        reason='conflict'
                    elif pos and pos[0]==i:
                        reason='filled'
                        occupied.add(c)
                        available-=pos[1]*(1+acct.fee)
                    elif len(occupied)>=4 or available<=1e-8:
                        reason='capacity'
                    elif c in occupied:
                        reason='same_coin'
                    elif x and occupied.intersection(x['blocks']):
                        reason='correlation'
                    elif x:
                        raise ValueError('unexplained block')
                    if x and bp==7:
                        status[x['id'],k]=reason
                for c,x in signals.items():
                    pos=acct.open.get(c)
                    if pos and pos[0]==i and pos[2]==1:
                        pnl[key][x['id']]=pos[1]/1000*x['net' if bp==7 else 'stress']
        if any(a.open for a in accounts.values()):
            raise ValueError('month end')
    cache(data)
    summary=[]
    for key,acct in accounts.items():
        row=acct.summary()
        row['strategy']=key[0]
        if len(pnl[key])!=row['longs'] or abs(sum(pnl[key].values())-row['long_net'])>.00501:
            raise ValueError('ledger')
        summary.append(row)
    if round(sum(pnl['base',7].values()),2)!=919.66 or round(sum(pnl['mixed',7].values()),2)!=1756.94:
        raise ValueError('reference drift')
    write('accounts',summary)
    write('attribution',[dict(bps=bp,before=k,after=l,**breakdown(pnl[k,bp],pnl[l,bp]))
          for bp in (7,14) for k,l in [('base','veto'),('base','half'),('veto','mixed'),('base','mixed')]])
    base=pnl['base',7]
    conflicts=[x for x in data if x['conflict']]
    def stat(group,xs):
        fills=[base[x['id']] for x in xs if x['id'] in base]
        return dict(group=group,n=len(xs),signal_net=round(sum(x['net'] for x in xs),2),
                    filled=len(fills),wins=sum(v>0 for v in fills),loss30=sum(v<=-30 for v in fills),
                    net=round(sum(fills),2))
    write('groups',[stat('conflicts',conflicts),stat('clean',[x for x in data if not x['conflict']])]+
        [stat(y,[x for x in conflicts if datetime.fromtimestamp(x['t'],timezone.utc).year==y]) for y in (2025,2026)]+
        [stat(c,[x for x in conflicts if x['coin']==c]) for c in COINS])
    for k in policies:
        for reason in ('capacity','correlation'):
            if k!='mixed' and sum(status[x['id'],k]==reason for x in data)!=accounts[k,7].count[reason]:
                raise ValueError('unmatched blocks')
    for year in (2025,2026):
        yearly=[x for x in data if datetime.fromtimestamp(x['t'],timezone.utc).year==year]
        write(str(year),[dict(coin=x['coin'],entry=x['t'],conflict=int(x['conflict']),
                        net_1000=round(x['net'],5),**{k:status[x['id'],k] for k in ('base','veto','mixed')}) for x in yearly])
    write('conflicts',[dict(coin=x['coin'],entry=x['t'],signal_net=round(x['net'],5),
        base_net=round(base[x['id']],5) if x['id'] in base else None) for x in conflicts])
    write('weeks',[dict(week=w,**{f'{k}_{bp}':round(a.weeks.get(w,0),5)
        for (k,bp),a in accounts.items()}) for w in sorted(set().union(*(a.weeks for a in accounts.values())))])


if __name__=='__main__':
    run(Path(sys.argv[1]))

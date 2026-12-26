"""M19.161–165: no search. Apply first-event exits to the M19.155 ledger."""
from pathlib import Path
import sys
import csv
from history import guard
from study155 import (prepare,decision,replay,PERIODS,MODES,write,qualifies,
                      summarize,top5,weekly)

CASES={'base':(False,None),'153':(True,None),'161':(False,'P'),'163':(False,'fade'),
       '153+P':(True,'P'),'153+fade':(True,'fade'),'153+both':(True,'both')}


def schedule(base,first,p,fade,rule):
    k,f=base
    if (base not in ((None,0),(120,.5),(60,1),(120,1),(180,1)) or
        first not in (None,60,120,180) or type(p)!=bool or type(fade)!=bool):
        raise ValueError('invalid plan')
    active={'P':p,'fade':fade,'both':p and fade,None:False}[rule]
    if first is None or not active:
        return [(k,f)] if f else []
    if not f or first<=k:
        return [(first,1.)]
    return [(k,f),(first,.5)] if f==.5 else [(k,f)]


def terms(left,coin,features,prices,bp,case,exclude):
    combined,rule=CASES[case]
    rows,changes=[],{}
    for row in left:
        t=row[0]
        r=features[coin,t]
        base=decision(r['phase'],r['first'],r['strong'],r['half'],153 if combined else 0)
        plan=schedule(base,r['first'],r['p'],r['fade'],None if t in exclude else rule)
        if plan:
            minute,f=plan[0]
            end,ret=prices[coin,t,bp,f]
            changes[t]=(end,ret,f)
            if len(plan)==2:
                # The earlier lot-rounded half remains unchanged. Reprice the residual
                # at the first OI trigger using full-sale returns for the residual only.
                final,r7=prices[coin,t,7,1.]
                _,r14=prices[coin,t,14,1.]
                if not end<final<row[1]:
                    raise ValueError('residual timing')
                row=(t,final,r7,r14,*row[4:])
        rows.append(row)
    return rows,changes


def known_entries():
    with Path(__file__).with_name('oi160.csv').open() as f:
        ids={int(r['entry']) for r in csv.DictReader(f) if r['shape']=='P'}
    if len(ids)!=5:
        raise ValueError('prior cohort')
    return ids


def run(root):
    from fade165 import enrich
    guard()
    groups,shorts,phase,decisions,prices,audit=prepare(root)
    enrich(root,audit)
    features={(r['coin'],r['entry']):r for r in audit}
    known=known_entries()
    if not all(features['ALGO',t]['p'] for t in known):
        raise ValueError('classification drift')
    for r in audit:
        r['known']=r['coin']=='ALGO' and r['entry'] in known
    write('signals165.csv',audit)
    scores,gates,attribution=[],[],[]
    for coin,rows in groups.items():
        for mode in MODES if coin=='ALGO' else ('adaptive',):
            for period,start,stop in PERIODS:
                left,right=([r for r in stream if start<=r[0]<stop] for stream in (rows,shorts))
                for bp in (7,14):
                    controls={}
                    for case in CASES:
                        parent='153' if case.startswith('153+') else 'base'
                        for skipped in ([False,True] if coin=='ALGO' and case not in ('base','153') else [False]):
                            adjusted,c=terms(left,coin,features,prices,bp,case,known if skipped else set())
                            trades,orders=replay(adjusted,right,c,bp,mode,coin)
                            if case in ('base','153'):
                                controls[case]=(trades,orders)
                            original,prior=controls[parent]
                            omit=top5(weekly(original))
                            base=summarize(original,omit)
                            s=summarize(trades,omit)
                            changed=[key for key in orders.keys() & prior.keys() if
                                     [x[0] for x in orders[key]]!=[x[0] for x in prior[key]]]
                            scores.append(dict(coin=coin,mode=mode,period=period,bp=bp,rule=case,
                                suppressed=skipped,parent=parent,n=len(orders),changed=len(changed),
                                added=len(orders.keys()-prior.keys()),lost=len(prior.keys()-orders.keys()),
                                net=s['total'],delta=s['total']-base['total'],dd_pct=s['dd_pct'],
                                ex5=s['own'],ex_parent5=s['common'],passed=qualifies(s,base)))
                            if (not skipped and mode=='adaptive' and period=='2024-26'
                                and bp==14 and case not in ('base','153')):
                                for key in sorted(changed):
                                    r=features[coin,key[1]]
                                    def pnl(book):
                                        return sum(part[2] for part in book[key])
                                    attribution.append(dict(coin=coin,rule=case,entry=key[1],phase=r['phase'],
                                        first=r['first'],p=r['p'],fade=r['fade'],known=r['known'],
                                        parent_end=prior[key][-1][0],end=orders[key][-1][0],
                                        account_trade_delta=pnl(orders)-pnl(prior)))
            for case in list(CASES)[2:]:
                checks=[r for r in scores if r['coin']==coin and r['mode']==mode and
                        r['period'] in ('2024-26','2024-25','2026') and r['rule']==case
                        and not r['suppressed']]
                if len(checks)!=6:
                    raise ValueError('gate')
                gates.append(dict(coin=coin,mode=mode,rule=case,passed=sum(r['passed'] for r in checks),
                                  accepted=all(r['passed'] for r in checks)))
    write('scores165.csv',scores)
    write('gates165.csv',gates)
    write('changes165.csv',attribution)
    import oi165
    oi165.run(root,audit)


if __name__=='__main__':
    run(Path(sys.argv[1]))

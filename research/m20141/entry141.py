"""Frozen protocol #2955. Ex ante veto followed by independent historical scoring."""
import csv, math, sys
from pathlib import Path
from collections import defaultdict
import engine, replay, features126
from features91 import spot, features
from trades81 import rounded
from gate96 import metrics
from engine import save, day


def decision(lookup,symbol,t):
    end=t-features126.BAR
    f=lookup(symbol,end)
    if f is None or any(not math.isfinite(x) for x in (f[0],f[2])):
        return dict(asof=end,asset=None,btc=None,missing=True,blocked=True)
    return dict(asof=end,asset=f[0],btc=f[2],missing=False,blocked=f[0]<min(0,f[2]))


def diagnostics(rows):
    groups=defaultdict(list)
    for x in rows:
        for period in (x['era'],str(day(x['entry']).year)):
            groups[x['base'],x['bp'],period].append(x)
    for (base,bp,period),g in sorted(groups.items()):
        veto=[x for x in g if x['blocked']]
        losses=sum(x['net']<0 for x in g)
        hits=sum(x['net']<0 for x in veto)
        yield dict(base=base,bp=bp,period=period,n=len(g),losses=losses,
                   loss_pct=100*losses/len(g),missing=sum(x['missing'] for x in g),
                   blocked=len(veto),caught=hits,missed_wins=sum(x['net']>0 for x in veto),
                   precision_pct=100*hits/len(veto) if veto else None,
                   recall_pct=100*hits/losses if losses else None,
                   avoided=-sum(min(x['net'],0) for x in veto),
                   forfeited=sum(max(x['net'],0) for x in veto),
                   direct=-sum(x['net'] for x in veto))


def stress(rows):
    pnl=defaultdict(float)
    for x in rows:
        pnl[x['sleeve'],x['symbol'],x['entry']]+=x['pnl']
    wins=sorted((v for v in pnl.values() if v>0),reverse=True)
    return math.fsum(pnl.values())-math.fsum(wins[:5])


def run(root,terms,prices,out):
    lookup=features126.build(root)
    panel=spot(root)
    btc=replay.load_btc(prices)
    scores,detail=[],[]
    with (Path(__file__).resolve().parent.parent/'m20101/scenarios.csv').open() as f:
        ref={(x['era'],int(x['bp']),x['model']):x for x in csv.DictReader(f) if x['scope']=='pair'}
    for original in engine.inputs(terms):
        era,bp,algo,long,changes=original
        fixed=engine.simulate(*original,'fixed')[0]
        live={(r['sleeve'],r['entry']) for r in fixed}
        algo=[x for x in algo if ('algo',x[0]) in live]
        long=[x for x in long if ('long',x[0]) in live]
        weights={x[0]:replay.weight(replay.btc_window(btc,x[0])) for x in algo+long}
        gate={(t,s):features(s,t,*panel)['passed'] for t,_,_,_,s in long}
        flags={(t,s):decision(lookup,s,t) for t,_,_,_,s in long}
        for base in ('fixed','defensive'):
            variants={'hold':long,'veto':[x for x in long if not flags[x[0],x[-1]]['blocked']]}
            if base=='defensive':
                variants['cash_below']=[x for x in long if weights[x[0]]==1]
            for name,subset in variants.items():
                case=era,bp,algo,subset,changes
                rows=replay.book(case,base,weights,gate,{})
                key=base if name=='hold' else base+'_'+name
                save(out/f'{key}_{era}_{bp}.csv',rows)
                v=metrics(root,era,bp,key,'pair',rows)
                actual={(x['entry'],x['symbol']):x['pnl'] for x in rows if x['sleeve']=='long'}
                if name=='hold':
                    if base=='fixed' and rows!=fixed:
                        raise ValueError('baseline')
                    old=ref[era,bp,base]
                    for field in ('net','without5weeks','dd15_pct','cost','funding','entries','missing'):
                        if abs(float(old[field])-v[field])>1e-6:
                            raise ValueError(field)
                    baseline=v['net']
                    original_pnl=actual
                    for (t,s),net in actual.items():
                        detail.append(dict(base=base,era=era,bp=bp,symbol=s,entry=t,net=net,**flags[t,s]))
                if actual.keys()!=original_pnl.keys() & {(x[0],x[-1]) for x in subset}:
                    raise ValueError('unexpected replacement')
                delta=v['net']-baseline
                direct=-sum(p for k,p in original_pnl.items() if k not in actual)
                ex=stress(rows)
                scores.append(dict(**v,reference=base,delta=delta,direct=direct,indirect=delta-direct,
                                   without5entries=ex,passed=delta>0 and min(ex,v['net'],v['without5weeks'])>0
                                   and v['dd15_pct']<15))
    if len(detail)!=862:
        raise ValueError('coverage')
    save(out/'flags.csv',detail)
    save(out/'diagnostics.csv',rounded(diagnostics(detail)))
    save(out/'scores.csv',rounded(scores))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))

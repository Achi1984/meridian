"""One fixed rule. No re-ranking, no replacement of blocked positions."""
import csv,math,sys
from pathlib import Path
import risk51
from engine import inputs,simulate,B,save,day
from results import isolated,Sink
from features91 import spot,features
from trades81 import rounded
from copilot50 import without5

MODES=('fixed','gate','algo_only','cash')


def run_case(case,panel):
    era,bp,algo,long,changes=case
    fixed=simulate(*case,'fixed')[0]
    universe={(x['entry'],x['symbol']) for x in fixed if x['sleeve']=='long'}
    flags={key:features(key[1],key[0],*panel)['passed'] for key in universe}
    passed=[r for r in long if flags.get((r[0],r[4]),False)]
    for mode in MODES:
        if mode=='fixed':
            rows=fixed
        elif mode=='cash':
            rows=[r for r in fixed if r['base']!=B]
        else:
            rows=simulate(era,bp,algo,passed if mode=='gate' else [],changes,'fixed')[0]
        if mode=='gate':
            seen={(x['entry'],x['symbol']) for x in rows if x['sleeve']=='long'}
            if seen!={k for k in flags if flags[k]}:
                raise ValueError('membership changed')
        yield mode,rows


def metrics(root,era,bp,mode,scope,rows):
    subset=[r for r in rows if scope=='pair' or r['base']==B]
    scale=1 if scope=='pair' else .5
    book=subset if scale==1 else isolated(subset)
    m=risk51.evaluate(root,era,bp,book,Sink())
    net=math.fsum(r['pnl'] for r in subset)
    if abs(m[6]*scale-net)>1e-6:
        raise ValueError('pnl')
    ex=without5([(day(r['exit']).isoformat(),r['pnl']) for r in subset])
    return dict(era=era,bp=bp,scope=scope,model=mode,capital=1000*scale,
                longs=len({r['entry'] for r in subset if r['sleeve']=='long'}),
                entries=len({(r['entry'],r['sleeve'],r['base']) for r in subset}),
                net=net,without5weeks=ex,dd15_pct=m[-1],missing=m[3],cost=m[7]*scale,
                funding=m[8]*scale)


def replay(data,terms,out):
    panel=spot(data)
    scores=[]
    for case in inputs(terms):
        era,bp=case[:2]
        baseline={}
        for mode,rows in run_case(case,panel):
            for scope in ('rotation','pair'):
                values=metrics(data,era,bp,mode,scope,rows)
                n=values['net']
                if mode=='fixed':
                    baseline[scope]=n
                delta=n-baseline[scope]
                scores.append(dict(**values,delta=delta,
                    eligible=delta>0 and n>0 and values['without5weeks']>0 and values['dd15_pct']<15))
    save(out/'gates.csv',rounded(scores))

if __name__=='__main__':
    replay(*map(Path,sys.argv[1:]))

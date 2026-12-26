"""M19.45. Compare only information available before the order."""
from sources import PEERS, CONTROLS, anchors, get_times, read_closes, guard, Path, sys, json, hashlib, datetime, timezone
from algo import STEP, START, CUT, END, candidates, select, pressure, simulate, load, save, median
import csv

def performance(closes,t):
    start,end=anchors(t)
    return 100*(closes[end]/closes[start]-1)

def compare(panel,t):
    returns={s:performance(panel[s],t) for s in ('ALGO',*CONTROLS)}
    returns['peers']=median(returns[s] for s in PEERS)
    return returns,{s:returns['ALGO']>returns[s] for s in ('BTC','ETH','peers')}

def run(root,prior,out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    ref=Path(__file__).resolve().parents[2]/'m194'
    pins=json.loads((ref/'pins.json').read_text())
    for name in ('ALGO.json','ALGO_bars.json','ALGO_perp.npz','ALGO_spot.npz'):
        if hashlib.sha256((prior/name).read_bytes()).hexdigest()!=pins[name]:raise ValueError(name)
    times=get_times(prior)
    b,r,start=load(prior)
    sig=select(candidates(b),*pressure(prior))
    base={i:1 for i,d in sig.items() if d==1 and b[i]['time']>=start+100*STEP and b[i]['time']+16*STEP<END}
    if [b[i]['time'] for i in base]!=times:raise ValueError('raw signal mismatch')
    needed={x for t in times for x in anchors(t)}
    checks={}
    panel={}
    liquidity=[]
    for s in ('ALGO',*CONTROLS):
        turnover={}
        panel[s]=read_closes(prior if s=='ALGO' else root,s,needed,checks,turnover)
        totals=[sum(turnover[t-i*STEP] for i in range(1,97)) for t in times]
        liquidity.append(dict(symbol=s,signals=len(times),min_quote_usdt_24h=round(min(totals),2),median_quote_usdt_24h=round(median(totals),2)))
    save(out/'liquidity.csv',liquidity)
    digest=hashlib.sha256(json.dumps(checks,sort_keys=True).encode()).hexdigest()
    pin=Path(__file__).with_name('archive.sha256')
    if pin.exists() and digest!=pin.read_text().strip():raise ValueError('archive mismatch')
    (out/'archive.sha256').write_text(digest+'\n')
    print(len(checks),'verified archives',len(needed),'anchors per symbol')
    signals=[]
    selected={'base':base}
    for key in ('BTC','ETH','peers'):
        for sign in ('gt','le'):selected[key+'_'+sign]={}
    for t in times:
        returns,status=compare(panel,t)
        signals.append(dict(entry_ms=t,entry_utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
                            **{k:round(v,8) for k,v in returns.items()},**{'gt_'+s:int(v) for s,v in status.items()}))
        for key,yes in status.items():selected[key+('_gt' if yes else '_le')][(t-START)//STEP]=1
    with (ref/'runs.csv').open() as f:control={row['run']:row for row in csv.DictReader(f)}
    results=[]
    for label,a,z in [('full',start,END),('older',start,CUT),('repeat',CUT,END)]:
        for cost in (7,14):
            reference=set()
            for variant,indices in selected.items():
                row,trades=simulate(b,r,indices,a,z,'long',cost,f'{label}_{variant}_{cost}')
                entries={x['entry'] for x in trades}
                if variant=='base':
                    reference=entries
                    prev=control[f'{label}_long_{cost}']
                    for k in ('n','wins','dd_pct','net','no3','no5w','fees','funding'):
                        if abs(float(prev[k])-row[k])>1e-6:raise ValueError((label,cost,k))
                    if label=='full' and cost==7:
                        for x in signals:x['base_booked']=int(x['entry_ms'] in entries)
                nraw=sum(a+100*STEP<=b[i]['time']<z-16*STEP for i in indices)
                results.append(dict(period=label,bps=cost,variant=variant,signals=nraw,added=len(entries-reference),**row))
    save(out/'signals.csv',signals)
    save(out/'accounts.csv',results)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

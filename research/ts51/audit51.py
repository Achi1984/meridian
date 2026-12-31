"""Read-only, bounded review of the fixed #3272 evidence."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
from collections import defaultdict
from statistics import median
import csv, json, math

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
def read(f):
    return json.loads((DATA/(f+'.json')).read_text())
def rows(f):
    with (DATA/(f+'.csv')).open() as h:return list(csv.DictReader(h))
def check(condition):
    if not condition:raise ValueError('inconsistent evidence')
def match(a,b):
    check(math.isfinite(a) and abs(a-b)<1e-7)
def day(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
def stats(net,cost,times):
    check(len(net)==len(cost)==len(times)>0 and min(cost)>=0)
    days=defaultdict(float)
    for t,n in zip(times,net):days[day(t)]+=n
    ex=lambda a:sum(a)-sum(sorted([x for x in a if x>0],reverse=True)[:3])
    doubled=[n-c for n,c in zip(net,cost)]
    return dict(n=len(net),net=sum(net),doubled=sum(doubled),no3=ex(net),stress_no3=ex(doubled),
                days=len(days),no_best_day=sum(net)-max(0,max(days.values())),
                profit_factor=sum(n for n in net if n>0)/-sum(n for n in net if n<0) if min(net)<0 else None)

def paper(exits,snap,events):
    out={}
    for id,key in [('algo-120/V12.61','v12-algo-120'),('algo-240/V12.67','v12-algo-240'),('wld-breakout-forward/baseline','paper-dashboard-data')]:
        account=snap[key]
        group=sorted([r for r in exits if r['strategy_id']==id],key=lambda r:int(r['exit_ms']))
        wld=key=='paper-dashboard-data'
        detail=account['ledger'] if wld else events[id.split('/')[0]]
        lookup={r['exit_bar_ms' if wld else 'exit_time']:r for r in detail}
        check(len(group)==len(set(r['exit_ms'] for r in group))==len(lookup)==len(detail)==account['closed'])
        costs=[];net=[];times=[]
        for r in group:
            t=int(r['exit_ms'])
            check(t in lookup and t<=account['observed'])
            e=lookup[t]
            c=sum(float(r[k]) for k in (('fees','slippage') if wld else ('entry_fee','exit_fee')))
            n=float(r['gross'])-c-float(r['funding_paid'])
            match(n,float(r['net']))
            match(n,e['net'])
            if not wld:
                match((e['price']-e['entry'])*e['qty'],float(r['gross']))
                check([e['at'],t,e['net']] in account['entries'])
            costs.append(c);net.append(n);times.append(t)
        match(sum(net),account['net'])
        out[id]=stats(net,costs,times)
        if wld:
            delay=[(e['signal_observed_ms']-e['entry_ms'])/60000 for e in detail]
            match(account['net']+account['open'],account['marked'])
            out[id].update(delayed=sum(d>0 for d in delay),median_minutes=median(delay),
                           catchup=sum(e['entry_catchup'] for e in detail),open_mark=account['open'],marked=account['marked'])
    check(len(exits)==sum(v['n'] for v in out.values()))
    a,b=[{e['at']:e for e in events[k]} for k in ('algo-120','algo-240')]
    check(len(a)==len(events['algo-120']) and len(b)==len(events['algo-240']))
    common=sorted(a.keys()&b.keys())
    diffs=[a[t]['net']-b[t]['net'] for t in common]
    out['paired_deltas']=dict(wins_120=sum(d>0 for d in diffs),median=median(diffs),
        sum=sum(diffs),without_largest=sum(diffs)-max(diffs))
    out['paired']=dict(shared=len(common),unique=len(a.keys()|b.keys()),
        common_net=[sum(book[t]['net'] for t in common) for book in (a,b)],
        shared_exit_days=len(set(day(e['exit_time']) for e in a.values())&set(day(e['exit_time']) for e in b.values())))
    alt={}
    for k in ('fixed','protect','momentum','both'):
        picks=[e['alternatives'][k] for e in b.values()]
        for e,p in zip(b.values(),picks):
            match((p['price']-e['entry'])*e['qty']-p['funding']-p['cost'],p['net'])
            match(p['net']-p['cost'],p['stress'])
        alt[k]=stats(*[[p[f] for p in picks] for f in ('net','cost','exit_time')])
    match(alt['fixed']['net'],out['algo-240/V12.67']['net'])
    out['conditional_only']=alt
    return out

def re134(scores):
    by={}
    for r in scores:
        if r['model'] in ('RE134','RE81','hold'):
            group=by.setdefault((r['era'],r['cost'],r['lag']),{})
            check(r['model'] not in group)
            group[r['model']]=r
    check(set(by)=={(a,b,c) for a in ('early','late') for b in ('base','stress') for c in ('1','2')})
    out={}
    for m in ['RE134','RE81','hold']:
        check(all(m in g for g in by.values()))
        series=lambda k:[float(g[m][k]) for g in by.values()]
        out[m]=dict(min_cagr=min(series('cagr')),max_dd=max(series('dd')),min_no5=min(series('no5')),
                    pass_count=sum(g[m]['passes']=='True' for g in by.values()),
                    late_base=by['late','base','1'][m])
        if m!='RE134':
            out[m]['RE134_wins']={k:sum(sign*(float(g['RE134'][k])-float(g[m][k]))>0 for g in by.values())
                                 for k,sign in [('cagr',1),('dd',-1),('calmar',1)]}
    return out

def momentum(weeks):
    res={}
    for r in rows('ranking'):
        v=sorted([w for w in weeks if w['model']==r['model']],key=lambda w:w['entry'])
        check(len(v)==53 and len(set(w['entry'] for w in v))==53)
        net=[float(w['net']) for w in v]
        for k,a in [('end',net),('ex_best5',sorted(net)[:-5]),('stress',[float(w['stress']) for w in v])]:
            match(1000*math.prod(1+x for x in a),float(r[k]))
        res[r['model']]=r
    check(set(res)=={'raw','residual'})
    return res

def report():
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        check(sha256((ROOT/name).read_bytes()).hexdigest()==digest)
    annual=read('annual')
    for s in annual.values():
        match(s['net']-s['fees'],s['stress'])
        match(s['stress']-sum(x['stress'] for x in s['removed']),s['stress_without3'])
    venues=[r for r in rows('venues') if r['period']=='common' and r['execution']==r['signal'] and r['cost']=='2']
    check(len(venues)==2)
    return dict(paper=paper(rows('exits'),read('snap'),read('events')),RE=re134(rows('scores')),
        ALGO240_binance={k:v['net'] for k,v in annual.items()},
        ALGO240_common_stress_no3={r['signal']:float(r['no3']) for r in venues},
        OKX_split_stress_no3=[[r['start'],r['minutes'],float(r['ex3'])] for r in rows('periods') if r['minutes'] in ('120','240') and r['cost_factor']=='2'],
        momentum=momentum(rows('weeks')),selection=read('diagnostics'),approved=[])
if __name__=='__main__':print(json.dumps(report(),indent=2,allow_nan=False))

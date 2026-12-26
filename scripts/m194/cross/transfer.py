"""M19.30. Same MQ11 replayer; gate the candidate index list before allocation."""
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
from pathlib import Path
from unittest.mock import patch
import csv, hashlib, io, json, math, sys, zipfile
from fetch import BASE, HERE, DATES, filename, guard, candidates
import replay
from ledger import save
from replay import STEP, START, END

MIN_TURNOVER=1_000_000
VARIANTS=('base','pressure','liquid_base','liquid_pressure')

def parse(x,unit):
    t,rem=divmod(int(x[0]),unit)
    guard(t)
    volume,quote,buy=map(float,(x[5],x[7],x[9]))
    if (rem or t%STEP or int(x[6])!=(t+STEP)*unit-1 or
            not 0<=buy<=volume<math.inf or not 0<=quote<math.inf):
        raise ValueError('bad candle')
    return t,(volume,buy,quote)

def market(folder,s,leg,pinned):
    guard()
    code=('1000' if leg=='perp' and s in ('PEPE','SHIB') else '')+s
    panel={}
    fingerprint=hashlib.sha256()
    for d in DATES:
        path=folder/filename(code,d)
        if not path.exists():return None,'missing_'+d
        guard()
        raw=path.read_bytes()
        sha=hashlib.sha256(raw)
        if leg=='perp' and sha.hexdigest()!=pinned[path.name]: raise ValueError(path.name)
        fingerprint.update(sha.digest())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            if fn!=path.stem+'.csv':raise ValueError(fn)
            for x in csv.reader(io.StringIO(z.read(fn).decode())):
                if x[0]=='open_time':continue
                t,bar=parse(x,1000 if leg=='spot' else 1)
                if t<START:continue
                if t in panel:raise ValueError('duplicate')
                panel[t]=bar
    if sorted(panel)!=list(range(START,END,STEP)):return None,'gap'
    return [panel[t] for t in sorted(panel)],fingerprint.hexdigest()

def majority(spot,perp):
    return spot[0]>0 and perp[0]>0 and spot[1]<=spot[0]/2 and perp[1]>perp[0]/2

def turnover(panel,i):
    if i<96:raise ValueError('warmup')
    return math.fsum(r[2] for r in panel[i-96:i])

def choose(indices,spot,perp):
    chosen={k:[] for k in VARIANTS}
    for i in indices:
        chosen['base'].append(i)
        hit=majority(spot[i-1],perp[i-1])
        if hit:chosen['pressure'].append(i)
        if min(turnover(spot,i),turnover(perp,i))>=MIN_TURNOVER:
            chosen['liquid_base'].append(i)
            if hit:chosen['liquid_pressure'].append(i)
    return chosen

def simulate(s,b,r,variant,indices,cost):
    ledger=[]
    # Only replace the computed signal schedule for this call. No change to source.
    with patch.object(replay,'signals',lambda bars,vol:indices):
        row=replay.simulate(s,b,r,[],variant,cost,ledger)
    weeks=defaultdict(float)
    for t in ledger:
        weeks[datetime.fromtimestamp(t['entry_ms']/1000,timezone.utc).isocalendar()[:2]]+=t['net']
    row['no5w']=round(sum(weeks.values())-sum(sorted([x for x in weeks.values() if x>0],reverse=True)[:5]),6)
    row['variant']=row.pop('volume')
    return row

def compare(results):
    rows=[]
    for cost in (7,14):
        for prefix in ('','liquid_'):
            table={(x['symbol'],x['variant']):x for x in results if x['bps']==cost and x['symbol'] not in ('BTC','ALGO')}
            syms=sorted(s for s,v in table if v==prefix+'base')
            for variant in ('base','pressure'):
                v=[table[s,prefix+variant] for s in syms]
                diff=[round(x['net']-table[s,prefix+'base']['net'],6) for x,s in zip(v,syms)]
                rows.append(dict(bps=cost,variant=prefix+variant,markets=len(v),active=sum(x['trades']>0 for x in v),
                                 trades=sum(x['trades'] for x in v),positive=sum(x['net']>0 for x in v),
                                 median_net=round(median(x['net'] for x in v),6),median_dd_pct=round(median(x['dd_pct'] for x in v),6),
                                 positive_no3=sum(x['no3']>0 for x in v),positive_no5w=sum(x['no5w']>0 for x in v),
                                 better=sum(d>0 for d in diff),tied=sum(d==0 for d in diff),worse=sum(d<0 for d in diff),
                                 median_delta=round(median(diff),6)))
    return rows

def run(archive,perpfolder,spotfolder,out):
    guard()
    if replay.digest(archive)!=replay.OKX:raise ValueError('archive')
    with (BASE/'inputs.csv').open() as f:
        pinned={x['file']:x['sha256'] for x in csv.DictReader(f)}
    with (BASE/'results.csv').open() as f:
        ref={(x['symbol'],int(x['bps'])):x for x in csv.DictReader(f) if x['days']=='60' and x['volume']=='OKX'}
    results,coverage=[],[]
    allowed=set(candidates())
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if name.endswith('/results.json'):continue
            guard()
            s=Path(name).stem if name!='archive/output/history.json' else 'BTC'
            b,r=replay.validate(json.loads(z.read(name)),START)
            spot,ps=market(spotfolder,s,'spot',pinned) if s in allowed else (None,'not_checked')
            perp,pp=market(perpfolder,s,'perp',pinned) if s in allowed else (None,'not_in_M19.10')
            c=dict(symbol=s,spot=ps,perp=pp,usable=int(spot is not None and perp is not None),
                   spot_min_24h='',perp_min_24h='',min_both_at_signals='')
            coverage.append(c)
            if not c['usable']:continue
            assignments=choose(replay.signals(b,[x['volume'] for x in b]),spot,perp)
            for panel,k in ((spot,'spot_min_24h'),(perp,'perp_min_24h')):
                c[k]=round(min(turnover(panel,i) for i in range(96,len(b))),3)
            if assignments['base']:
                c['min_both_at_signals']=round(min(min(turnover(panel,i) for panel in (spot,perp)) for i in assignments['base']),3)
            for cost in (7,14):
                for variant,indices in assignments.items():
                    x=simulate(s,b,r,variant,indices,cost)
                    if variant=='base':
                        if any(abs(x[k]-float(ref[s,cost][k]))>1e-6 for k in ('signals','trades','dd_pct','net','no3')):
                            raise ValueError(('baseline',s))
                    results.append(x)
    out.mkdir(exist_ok=True,parents=True)
    if (HERE/'coverage.csv').exists():
        with (HERE/'coverage.csv').open() as f:
            if [(r['symbol'],r['spot'],r['perp']) for r in csv.DictReader(f)]!=[(r['symbol'],r['spot'],r['perp']) for r in coverage]:
                raise ValueError('coverage changed')
    for file,rows in [('coverage',coverage),('paths',results),('summary',compare(results))]:save(out/(file+'.csv'),rows)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

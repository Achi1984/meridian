"""WT90. Historical inputs on an absolute UTC grid. No interpolation."""
from concurrent.futures import ThreadPoolExecutor
import json
from datetime import datetime,timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'wt60'))
import collect
from collect import f

BAR, stamp = f.BAR, f.stamp
START, END = stamp(2021,12,30), stamp(2025,12)
COUNT = (END-START)//BAR
COINS = ('BTC','ALGO','SOL')
MONTHS = [(2021,12)] + [(y,m) for y in range(2022,2026) for m in range(1,13)]
# WT30 stamps absolute UTC, but expresses outputs relative to its own origin.
SHIFT = (f.START-START)//BAR


def index(t):
    return (t-START)//BAR


def _validate(row, expected):
    t=f.ms(row[0])
    if t!=expected:
        raise ValueError(f'gap or duplicate: expected {expected}, observed {t}')
    if float(row[5])==0:
        price=float(row[1])
        if not (0<price<float('inf') and all(float(v)==price for v in row[2:5])
                and float(row[9])==0 and f.ms(row[6])==t+BAR-1):
            raise ValueError(f'inconsistent halted bar at {t}')
        return (price,price,price,price,0.,0.)
    return f._bar(row)


def _month(task):
    s,ym,nxt=task
    lo,hi=max(stamp(*ym),START),stamp(*nxt)
    year,month=ym
    files,bars,grid,rates={},[],{},{}
    def url(kind):
        return f.source(s+'USDT',month,kind).replace('-2026-',f'-{year}-')
    try:
        raw={}
        for row in f.rows(url('15m'),files):
            t=f.ms(row[0])
            if t<START:
                continue
            if t in raw or t%BAR or not lo<=t<hi:
                raise ValueError(f'bad bar {t}')
            raw[t]=row
        for day in range(lo,hi,96*BAR):
            required=range(day,day+96*BAR,BAR)
            if all(t in raw for t in required):
                continue
            date=datetime.fromtimestamp(day/1000,timezone.utc).date()
            daily=url('15m').replace('/monthly/','/daily/').replace('.zip',f'-{date.day:02}.zip')
            recovered={}
            for row in f.rows(daily,files):
                t=f.ms(row[0])
                if t not in required or t in recovered:
                    raise ValueError(f'bad daily grid {t}')
                recovered[t]=_validate(row,t)
                if t in raw and recovered[t]!=_validate(raw[t],t):
                    raise ValueError(f'daily conflict {t}')
                raw[t]=row
            print('H90 daily',s,str(date),len(recovered),flush=True)
        for t in range(lo,hi,BAR):
            bars.append(_validate(raw[t],t))
        if s!='BTC':  # BTC only supplies closed prices.
            for row in f.rows(url('fundingRate'),files):
                t,h,r=f.funding(row)
                if t<START:
                    continue
                if not lo<=t<hi or t in grid:
                    raise ValueError(f'bad funding timestamp {t}')
                grid[t],rates[index(t)]=h,r
    except Exception as exc:
        raise RuntimeError(f'{s} {year}-{month:02}: {exc}') from exc
    return s,bars,grid,rates,files


def get(manifest='sources.json'):
    data,rates,grids,oi,events=({s:factory() for s in COINS}
                              for factory in (list,dict,dict,dict,dict))
    files,failed,samples={},{},[]
    months=[(s,ym,nxt) for ym,nxt in zip(MONTHS,MONTHS[1:]) for s in COINS]
    tasks=[('SOL',stamp(*ym)) for ym in MONTHS[1:-1]]
    days=[('ALGO',t) for t in range(START,END,96*BAR)]
    with ThreadPoolExecutor(5) as pool:
        for s,b,g,r,source in pool.map(_month,months):
            data[s].extend(b)
            grids[s].update(g)
            rates[s].update(r)
            files.update(source)
        for (_,t),(_,values,url,digest,problem) in zip(tasks,pool.map(collect._sample,tasks)):
            if not digest:
                failed[url]=problem
                continue
            samples.append(index(t))
            events['SOL'].update({i+SHIFT:v for i,v in values.items()})
            files[url]=digest
    print('H90 halted',{s:[j for j,x in enumerate(b) if not x[4]] for s,b in data.items()},flush=True)
    gaps={'BTC':set()}
    for s in ('ALGO','SOL'):
        gaps[s]={index(t) for t in f.gaps(grids[s],START,END)}
    print('H90 grids', {s:len(b) for s,b in data.items()},'funding',
          {s:len(v) for s,v in rates.items()},'missing',gaps,flush=True)
    with ThreadPoolExecutor(8) as pool:
        for _,values,source,problem in pool.map(f._daily,days):
            if problem:
                failed[problem[0]]=problem[1]
                continue
            oi['ALGO'].update({i+SHIFT:v for i,v in values.items()})
            files.update(source)
    coverage={}
    for y in range(2022,2026):
        a,b=index(stamp(y,1)),min(index(stamp(y+1,1)),COUNT)
        coverage[y]=dict(bars=b-a,oi=sum(a<=i<b for i in oi['ALGO']),
                         samples=sum(a<=i<b for i in samples),
                         messages=sum(len(v) for i,v in events['SOL'].items() if a<=i<b))
        print('H90',y,coverage[y],flush=True)
    print('H90 exclusions',len(failed),list(failed.items())[:2],flush=True)
    if manifest:
        Path(manifest).write_text(json.dumps(dict(start=START,end_exclusive=END,
            missing={s:sorted(g) for s,g in gaps.items()},sources=files,failures=failed,
            coverage=coverage,sample_indices=samples),sort_keys=True,indent=2)+'\n')
    return data,rates,gaps,oi,events

"""WT91–120: same archive checks and signed-event clock as WT90."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt90'))
from history import START, BAR, stamp, index, SHIFT, f, collect, _month

END=stamp(2026,12)
COUNT=index(END)
ALTS=('SOL','ALGO')
COINS=(*ALTS,'BTC','ETH')
MONTHS=[(2021,12)]+[(y,m) for y in range(2022,2027) for m in range(1,13)]
SAMPLES=[(s,stamp(*ym)) for ym in MONTHS[1:-1] for s in ALTS]
DAYS=[(s,t+offset) for s,t in SAMPLES for offset in (0,96*BAR)]


def _warm(s,files):
    """Negative bar indices are funding observations only, never prices."""
    grid={}
    rates={}
    for month in (11,12):
        url=f.source(s+'USDT',month,'fundingRate').replace('-2026-','-2021-')
        for row in f.rows(url,files):
            t,h,r=f.funding(row)
            if t>=START:
                continue
            if t in grid or t<stamp(2021,month) or t>=stamp(2021,12) and month==11:
                raise ValueError(f'bad earlier funding timestamp {t}')
            grid[t]=h
            rates[index(t)]=r
    if f.gaps(grid,stamp(2021,11),START):
        raise ValueError('incomplete earlier funding')
    return rates


def get(manifest='sources.json'):
    data,rates,grid,oi,events=({s:factory() for s in COINS}
                              for factory in (list,dict,dict,dict,dict))
    files,failed={},{}
    sampled={s:[] for s in ALTS}
    months=[(s,ym,nxt) for ym,nxt in zip(MONTHS,MONTHS[1:]) for s in COINS]
    with ThreadPoolExecutor(6) as pool:
        for s,b,g,r,source in pool.map(_month,months):
            data[s].extend(b)
            if s in ALTS:
                grid[s].update(g)
                rates[s].update(r)
            files.update(source)
        for (_,t),(s,values,url,digest,problem) in zip(SAMPLES,pool.map(collect._sample,SAMPLES)):
            if not digest:
                failed[url]=problem
                continue
            sampled[s].append(index(t))
            events[s].update({i+SHIFT:v for i,v in values.items()})
            files[url]=digest
        for s,values,source,problem in pool.map(f._daily,DAYS):
            if problem:
                failed[problem[0]]=problem[1]
                continue
            oi[s].update({i+SHIFT:v for i,v in values.items()})
            files.update(source)
    gaps={s:set() for s in COINS}
    for s in ALTS:
        gaps[s]={index(t) for t in f.gaps(grid[s],START,END)}
        try:
            rates[s].update(_warm(s,files))
        except collect.ERRORS as exc:
            failed['warm-'+s]=str(exc)
    if any(len(v)!=COUNT for v in data.values()):
        raise ValueError('incomplete 15m archive')
    halted={s:[j for j,x in enumerate(b) if not x[4]] for s,b in data.items()}
    print('H120 bars',COUNT,'flat',{s:len(v) for s,v in halted.items()},flush=True)
    coverage={}
    for s in ALTS:
        coverage[s]={}
        for year in range(2022,2027):
            a,b=index(stamp(year,1)),min(index(stamp(year+1,1)),COUNT)
            coverage[s][year]=dict(samples=sum(a<=i<b for i in sampled[s]),
                oi=sum(a<=i<b for i in oi[s]),
                messages=sum(len(v) for i,v in events[s].items() if a<=i<b))
        print('H120',s,coverage[s],'gaps',sorted(gaps[s]),'warm',sum(i<0 for i in rates[s]),flush=True)
    print('H120 exclusions',len(failed),list(failed.items())[:2],flush=True)
    if manifest:
        Path(manifest).write_text(json.dumps(dict(start=START,end_exclusive=END,
            missing={s:sorted(g) for s,g in gaps.items()},sources=files,failures=failed,
            coverage=coverage,sample_indices=sampled,halted=halted),sort_keys=True,indent=2)+'\n')
    return data,rates,gaps,oi,events

"""One UT grid including BTC warmup and the following month for open exits."""
import json
from concurrent.futures import ThreadPoolExecutor
from archive270 import stamp,Path
from run import BAR,DAY,extension
from history import collect,_month,index,SHIFT,f
from extra import _klines

START=stamp(2026,10)
END=stamp(2026,12)
ORIGIN=START-DAY

def market():
    files={}
    grid={}
    rates={}
    series={}
    for s in ['BTC','SOL']:
        bars=[]
        day,meta,error=_klines(s,ORIGIN)
        if error:raise ValueError(error)
        files.update(meta)
        bars.extend(day[index(ORIGIN)+k] for k in range(96))
        for m in (10,11):
            _,bs,g,r,meta=_month((s,(2026,m),(2026,m+1)))
            bars.extend(bs)
            grid.update(g)
            rates.update({i-index(ORIGIN):v for i,v in r.items()})
            files.update(meta)
        assert len(bars)==(END-ORIGIN)//BAR
        series[s]=bars
    gaps=[index(t)-index(ORIGIN) for t in f.gaps(grid,START,END)]
    extra=extension.load(2026,12)
    shift=(END-START)//BAR
    for s,name in [('BTC','btc'),('SOL','bars')]:
        assert series[s][-96:]==extra[name][:96]
        series[s].extend(extra[name][96:])
    files.update(extra['sources'])
    rates.update({i+shift:v for i,v in extra['rates'].items()})
    gaps.extend(i+shift for i in extra['gaps'])
    oi={}
    ref={}
    with ThreadPoolExecutor(4) as pool:
        for _,obs,meta,err in pool.map(f._daily,[('SOL',day) for day in range(START,END+DAY,DAY)]):
            if err:raise ValueError(err)
            files.update(meta)
            oi.update({i+SHIFT-index(ORIGIN):v for i,v in obs.items()})
        for m in (10,11):
            _,events,url,h,error=collect._sample(('SOL',stamp(2026,m)))
            if error:raise ValueError(error)
            ref[m]=sorted(x for group in events.values() for x in group)
            files[url]=h
    print(len(oi),len(series['SOL']),len(series['BTC']),len(rates),len(gaps))
    return dict(bars=series['SOL'],btc=series['BTC'],oi=oi,rates=rates,gaps=gaps,ref=ref,files=files)

if __name__=='__main__':
    Path('context.json').write_text(json.dumps(market(),separators=(',',':')))

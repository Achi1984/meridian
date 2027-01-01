"""Frozen protocol #3867. Use the existing TTF150 accounting engine."""
from pathlib import Path
import sys, csv, math, json, hashlib, concurrent.futures
from datetime import timedelta
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'ttf150'))
import study150 as engine
from replay import COINS, MON, START, DAYS, panel, breadth, signal
from study import targets
from hourly import fetch
from run import atr

TRANSFER = ['BTC','LTC','LINK','DOT','ATOM','BCH']


def substitute(d):
    # Pure bijection to the five slots of the reference engine. BTC is common.
    result = {'BTC':d['BTC']}
    for slot,k in zip(COINS[1:],TRANSFER[1:]):
        bars = list(csv.reader(Path('data',k+'.csv').read_text().splitlines()))
        if [r[0] for r in bars]!=list(map(str,DAYS)):
            raise ValueError(k)
        values = [tuple(map(float,r[1:])) for r in bars]
        if any(len(r)!=3 or not all(0<x<math.inf for x in r) for r in values):
            raise ValueError(k)
        result[slot] = values
    return result


def setup(d,hot,bear):
    sig = {t:signal(d,t) for t in MON}
    return ({t:targets(s,'full') for t,s in sig.items()},hot,
            {t:s[0] for t,s in sig.items()},bear,breadth(d))


def hours(plan,names):
    jobs = set()
    for t,w in plan.items():
        for k in w:
            for day in DAYS[t:t+8]:
                jobs.add((names[COINS.index(k)],str(day)[:7]))
    Path('hour').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        return {(COINS[names.index(k)],day,h):v for m in pool.map(fetch,sorted(jobs))
                for (k,day,h),v in m.items()}


def fading(close,t):
    if t<15 or not all(0<x<math.inf for x in close[t-15:t]):
        raise ValueError('BTC lookback')
    return 1<close[t-1]/close[t-8]<close[t-8]/close[t-15]


def trailing(d):
    bars = list(csv.reader(Path('data/BTC.hl').read_text().splitlines()))
    if [r[0] for r in bars]!=list(map(str,DAYS)):
        raise ValueError('calendar')
    hl = [(float(h),float(l)) for _,h,l in bars]
    if not all(0<l<=min(o,c)<=max(o,c)<=h<math.inf
               for (h,l),(o,c,_) in zip(hl,d['BTC'],strict=True)):
        raise ValueError('BTC range')
    flags = {}
    for t in MON:
        entry = d['BTC'][t][0]
        peak = entry
        for j in range(t+1,min(t+7,len(DAYS))):
            close = d['BTC'][j-1][1]
            peak = max(peak,close)
            flags[j] = close>entry and peak-close>=atr(d['BTC'],hl,j-1)
    return flags


def variant(inputs,name,close,trail):
    plan,hot,phases,bear,div = inputs
    adjusted = {}
    for t,w in plan.items():
        factor = .5 if name=='fade' and fading(close,t) else 1.
        adjusted[t] = {} if bear[t] else {k:f*factor for k,f in w.items()}
    cuts = {t:x or (name=='trail' and trail.get(t,False)) for t,x in div.items()}
    return adjusted,hot,phases,bear,cuts


def analyze(rows,names):
    values = {r['day']:r['equity'] for r in rows}
    year = values['2024-12-31']/values['2023-12-31']
    dd = engine.attribution(rows)
    dd['gross'] = {name:dd['gross'][slot] for slot,name in zip(COINS,names)}
    return dict(without2024=round(rows[-1]['equity']/year,2),
                fixed_pct=round(100*(values['2024-10-02']/values['2024-03-31']-1),4),
                drawdown=dd)


def main():
    d = panel()
    a = engine.prepare(d)
    other = substitute(d)
    b = setup(other,a[1],a[3])
    trail = trailing(d)
    close = [r[1] for r in d['BTC']]
    reference = json.loads((ROOT/'ttf150/results.json').read_text())
    out,curves,checks = {},{},[]
    for label,bars,inputs,names,modes in [
            ('original',d,a,COINS,['base','loss','fade','trail']),
            ('transfer',other,b,TRANSFER,['base','loss'])]:
        quotes = hours(inputs[0],names)
        out[label] = {}
        for mode in modes:
            config = variant(inputs,mode,close,trail)
            for key,bp,lag,h in [('7bp_lag0',7,0,False),('21bp_lag0',21,0,False),
                                 ('21bp_hour',21,0,True),('21bp_lag1',21,1,False)]:
                result,rows,legs = engine.replay(bars,config,'loss' if mode=='loss' else 'bear',
                                                 bp,lag,quotes if h else None)
                if label=='original' and mode=='base':
                    if any(result[k]!=reference[key]['bear'][k] for k in ('end','dd','years','cost')):
                        raise ValueError('TTF135 drift')
                if h:
                    result['traded_asset_days'] = sum(r[2]!=r[3] for r in legs)
                if bp==7:
                    result.update(analyze(rows,names))
                    curves[label+'_'+mode] = [r['equity'] for r in rows]
                    if label=='original' and mode=='base':
                        with open('ttf135.csv','w') as f:
                            writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
                            writer.writeheader()
                            writer.writerows(rows)
                    if mode=='loss':
                        sundays = []
                        for i,r in enumerate(rows,START):
                            if i in config[0]:
                                loss = engine.loss_factor(sundays)<1
                                factor = 0 if config[3][i] else (.5 if config[1][i] else 1)*(.5 if loss else 1)
                                checks.append([label,r['day'],int(config[1][i]),int(config[3][i]),int(loss),factor])
                                if bool(config[0][i] and loss)!=('loss' in r['event']):
                                    raise ValueError('loss event')
                            if DAYS[i].weekday()==6:
                                sundays.append(r['equity'])
                    if mode=='trail':
                        result['additional_cut_signals'] = sum('cut' in r['event'] and not a[4][i]
                                                               for i,r in enumerate(rows,START))
                out[label].setdefault(key,{})[mode] = result
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*curves])
        for j,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(v[j],8) for v in curves.values()]])
    with open('factors.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['panel','day','hot','bear','loss','factor'])
        writer.writerows(checks)
    out['sha256'] = {str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in [Path('daily.csv'),Path('ttf135.csv'),Path('factors.csv'),
                               *sorted(Path('data').glob('*.csv')),Path('data/BTC.hl')]}
    Path('results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

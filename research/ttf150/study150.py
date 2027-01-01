"""Fixed protocol #3847. Run in research/ttf150."""
import sys, csv, json, math, hashlib
from pathlib import Path
from statistics import mean
from collections import Counter
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'ttf120'))
from replay import check_inputs, panel, breadth, COINS, MON, START, DAYS, WEEKS, signal, rebalance, summary, buy
from hourly import collect

MODES = ('ttf95','restore','bear','relative','loss')


def loss_factor(values):
    return .5 if len(values)>=3 and values[-1]<values[-2]<values[-3] else 1.


def downtrend(prices,t):
    if t<228:
        raise ValueError('warmup')
    avg = mean(prices[t-200:t])
    return prices[t-1]<avg<mean(prices[t-228:t-28])


def gross(before,after,prev,op,close):
    return before*(op-prev)+after*(close-op)


def prepare(d):
    _,plan = check_inputs(d)
    hot = {t:r['funding']=='True' for t,r in zip(MON,WEEKS,strict=True)}
    phase = {t:signal(d,t)[0] for t in MON}
    bear = {t:downtrend([r[1] for r in d['BTC']],t) for t in MON}
    return plan,hot,phase,bear,breadth(d)


def replay(d,inputs,mode,bp,lag=0,hour=None):
    plan,hot,phases,bear,div = inputs
    fee = bp/10000
    units = dict.fromkeys(COINS,0.)
    cash,fees = 1000.,0.
    events = Counter()
    sundays,curve,ledger,legs = [],[],[],[]
    phase,state,alert = 'cash','open',False
    reserved = {}
    for i in range(START,len(DAYS)):
        day,t = DAYS[i],i-lag
        prev = curve[-1] if curve else 1000.
        before = units.copy()
        op = {k:d[k][i][0] for k in COINS}
        if hour is not None:
            for k in COINS:
                if before[k] or plan.get(t,{}).get(k):
                    if hour[k,day,0]!=op[k] or not 0<hour[k,day,1]<math.inf:
                        raise ValueError((k,day,'price mismatch'))
                    op[k] = hour[k,day,1]
        old = {k:u*op[k] for k,u in units.items()}
        weak = {k for k in COINS[1:] if d[k][t-1][1]/d[k][t-8][1]<d['BTC'][t-1][1]/d['BTC'][t-8][1]}
        event = []
        if t in plan:
            phase,state,alert = phases[t],'open',hot[t]
            reserved = {}
            factor = .5 if alert else 1.
            w = plan[t].copy()
            if mode=='bear' and w and bear[t]:
                w = {}
                event.append('bear')
            if mode=='loss' and w and loss_factor(sundays)<1:
                factor *= .5
                event.append('loss')
            if mode=='relative':
                for k in sorted(weak.intersection(w)):
                    del w[k]
                    event.append('skip_'+k)
            w = {k:f*factor for k,f in w.items()}
            net,_ = rebalance(old,cash,w,fee)
            units = {k:net*w.get(k,0)/op[k] for k in COINS}
            cash = net*(1-sum(w.values()))
        elif any(units.values()):
            if mode=='relative':
                for k in sorted(weak):
                    if units[k]:
                        cash += old[k]*(1-fee)
                        units[k] = 0.
                        event.append('exit_'+k)
            if state=='open' and div[t] and any(units.values()):
                state = 'cut'
                event.append('cut')
                for k,u in units.items():
                    if u:
                        units[k] *= .5
                        reserved[k] = old[k]*.5*(1-fee)
                        cash += reserved[k]
            elif (mode=='restore' and state=='cut' and not div[t]
                  and d['BTC'][t-1][1]>d['BTC'][t-8][1]):
                state = 'back'
                event.append('back')
                for k,v in reserved.items():
                    cash -= v
                    units[k] += buy(v,op[k],fee)
                reserved = {}
        events.update(event)
        pnl = {}
        cost = 0.
        value = cash
        for k in COINS:
            last,close = d[k][i-1][1],d[k][i][1]
            pnl[k] = gross(before[k],units[k],last,op[k],close)
            charge = abs(units[k]-before[k])*op[k]*fee
            value += units[k]*close
            if i==len(DAYS)-1:
                charge += units[k]*close*fee
                value -= units[k]*close*fee
            cost += charge
            if before[k] or units[k]:
                legs.append([str(day),k,before[k],units[k],last,op[k],close,charge,pnl[k]-charge])
        if cash < -1e-8 or abs(value-prev-sum(pnl.values())+cost)>1e-7:
            raise ValueError(('ledger',day))
        fees += cost
        if day.weekday()==6:
            sundays.append(value)
        curve.append(value)
        ledger.append(dict(day=str(day),equity=value,phase=phase,weekly_warning=alert,
                           state=state,event=' '.join(event),cost=cost,net=value-prev,**pnl))
    return dict(**summary(curve,fees),events=dict(events)),ledger,legs


def attribution(rows):
    v = [1000.]+[r['equity'] for r in rows]
    peak,high,low,dd = 0,0,0,0
    for j,x in enumerate(v):
        if x>v[peak]:
            peak = j
        if x/v[peak]-1<dd:
            high,low,dd = peak,j,x/v[peak]-1
    window = rows[high:low]
    out = dict(peak=rows[high-1]['day'] if high else 'start',trough=rows[low-1]['day'] if low else 'start',
               high=v[high],low=v[low],dd=100*dd,days=len(window),
               recovered=next((x['day'] for x in rows[low:] if x['equity']>=v[high]),None))
    out['gross'] = {k:sum(r[k] for r in window) for k in COINS}
    out['cost'] = sum(r['cost'] for r in window)
    for k in ('phase','weekly_warning','state'):
        a = Counter()
        for row in window:
            a[str(row[k])] += row['net']
        out[k] = dict(a)
    out['worst'] = [(r['day'],r['net']) for r in sorted(window,key=lambda r:r['net'])[:5]]
    return out


def main():
    d = panel()
    inputs = prepare(d)
    hour = collect()
    old = json.loads((ROOT/'ttf120/results.json').read_text())
    out,series = {},{}
    for bp,lag,h in [(7,0,0),(21,0,0),(21,1,0),(21,0,1)]:
        key = f'{bp}bp_lag{lag}' if not h else '21bp_hour'
        block = out[key] = {}
        for mode in MODES:
            r,rows,legs = replay(d,inputs,mode,bp,lag,hour if h else None)
            block[mode] = r
            if mode=='ttf95' and not h:
                ref = old[key]['combined']
                if any(r[k]!=ref[k] for k in ('end','dd','years','cost')):
                    raise ValueError('baseline drift')
            if h:
                r['traded_asset_days'] = sum(x[2]!=x[3] for x in legs)
            if bp==7:
                series[mode] = [r['equity'] for r in rows]
                r['drawdown'] = attribution(rows)
                if mode=='ttf95':
                    with open('ledger.csv','w') as f:
                        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
                        writer.writeheader()
                        writer.writerows(rows)
                    with open('legs.csv','w') as f:
                        writer = csv.writer(f,lineterminator='\n')
                        writer.writerow(['date','coin','before','after','previous','execution','close','fees','net'])
                        writer.writerows(legs)
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['day',*MODES])
        for j,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(series[m][j],6) for m in MODES]])
    out['digests'] = {name:hashlib.sha256(Path(name).read_bytes()).hexdigest()
                      for name in ('ledger.csv','daily.csv','legs.csv')}
    Path('results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

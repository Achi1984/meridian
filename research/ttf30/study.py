"""TTF01-30. Run from this directory. No orders, no parameter selection."""
import csv, json, math, hashlib
from collections import Counter, defaultdict
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from statistics import mean

COINS = 'BTC ETH SOL XRP ADA BNB'.split()
DAYS = [date(2020,12,23)+timedelta(days=i) for i in range(2200)]
START = DAYS.index(date(2022,1,1))
MON = [i for i in range(START,len(DAYS)) if DAYS[i].weekday()==0]


def panel():
    out = {}
    for coin in COINS:
        rows = list(csv.reader(Path('data',coin+'.csv').read_text().splitlines()))
        if [r[0] for r in rows] != list(map(str,DAYS)):
            raise ValueError('calendar '+coin)
        values = [tuple(map(float,r[1:])) for r in rows]
        if any(len(r)!=3 or not all(math.isfinite(x) and x>0 for x in r) for r in values):
            raise ValueError('invalid bar '+coin)
        out[coin] = values
    return out


def signal(data,i,omit=None,keep_breadth=False):
    if i<200:
        raise ValueError('warmup')
    def above(k,n):
        return data[k][i-1][1] > mean(x[1] for x in data[k][i-n:i])
    def momentum(k):
        return data[k][i-1][1]/data[k][i-61][1]-1
    pool = [k for k in COINS[1:] if k!=omit and above(k,50)]
    pool.sort(key=momentum,reverse=True)
    broad = len(pool)+int(bool(keep_breadth and omit and above(omit,50)))>=3
    if above('BTC',200):
        phase = 'bull' if broad else 'weak'
    else:
        phase = 'recovery' if broad and above('BTC',50) else 'cash'
    leader = pool[0] if pool else None
    gap = momentum(leader)-momentum('BTC') if leader else None
    return phase,len(pool),leader,gap


def targets(sig,mode):
    phase,_,leader,gap = sig
    if mode=='hold' or mode=='sma' and phase in ('bull','weak'):
        return {'BTC':1}
    if phase=='cash' or mode=='sma':
        return {}
    if phase!='bull':
        return {'BTC':.5}
    if mode=='full' and gap is not None and gap>0:
        return {'BTC':.5,leader:.5}
    return {'BTC':1}


def rebalance(values,cash,w,fee):
    gross = cash+sum(values.values())
    net = gross
    for _ in range(12):
        turnover = sum(abs(w.get(k,0)*net-v) for k,v in values.items())
        net = gross-fee*turnover
    return net,turnover


def simulate(data,mode='full',bp=7,lag=0,omit=None,keep_breadth=False):
    fee = bp/10000
    units = dict.fromkeys(COINS,0.)
    cash = peak = annual = 1000.
    dd = costs = 0.
    years,ledger = {},[]
    pnl = Counter()
    for i in range(START,len(DAYS)):
        day = DAYS[i]
        if (mode=='hold' and i==START) or (mode!='hold' and i-lag in MON):
            sig = signal(data,i-lag,omit,keep_breadth)
            w = targets(sig,mode)
            old = {k:u*data[k][i][0] for k,u in units.items()}
            gross = cash+sum(old.values())
            net,turn = rebalance(old,cash,w,fee)
            costs += turn*fee
            for k in units:
                units[k] = net*w.get(k,0)/data[k][i][0]
            cash = net*(1-sum(w.values()))
            ledger.append(dict(day=str(day),phase=sig[0],count=sig[1],leader=sig[2],
                               gap=sig[3],asset=next((k for k in w if k!='BTC'),'-'),
                               equity=gross,cost=turn*fee))
        v = cash+sum(u*data[k][i][1] for k,u in units.items())
        if i==len(DAYS)-1:
            costs += (v-cash)*fee
            v -= (v-cash)*fee
        peak = max(peak,v)
        dd = min(dd,v/peak-1)
        if day.month==12 and day.day==31:
            years[day.year] = round(100*(v/annual-1),3)
            annual = v
    for j,row in enumerate(ledger):
        end = ledger[j+1]['equity'] if j+1<len(ledger) else v
        row['ret'] = end/row['equity']-1
        pnl[row['phase']] += end-row['equity']
    return dict(end=round(v,2),dd_pct=round(dd*100,3),cost=round(costs,2),
                years=years,phase_pnl={k:round(x,2) for k,x in pnl.items()}),ledger


def pressure(rows,i):
    a = rows[i-7:i]
    return sum(((c>o)-(c<o))*c*v for o,c,v in a)/sum(c*v for o,c,v in a)


def diagnostics(data,rows):
    fng = {datetime.fromtimestamp(int(x['timestamp']),timezone.utc).date():int(x['value'])
           for x in json.load(open('data/fng'))['data']}
    breadth = json.load(open('data/breadth.json'))
    buckets = defaultdict(list)
    for i,row in zip(MON,rows):
        # Saturday index and previous Sunday's CMC archive. No Monday data in signals.
        f = fng.get(DAYS[i-2])
        b = breadth.get(str(DAYS[i-8]))
        row.update(btc=pressure(data['BTC'],i),
                   alt=mean(pressure(data[k],i) for k in COINS[1:]),
                   fear=f,positive99=b[0] if b else None,beat99=b[1] if b else None)
        if i+7>=len(DAYS):
            continue
        def forward(k):
            return data[k][i+7][0]/data[k][i][0]-1
        btc = forward('BTC')
        excess = mean(forward(k) for k in COINS[1:])-btc
        for key,cut in [('btc',0),('alt',0),('fear',50),('positive99',49.5),('beat99',49.5)]:
            if row[key] is not None:
                buckets[key+('+' if row[key]>cut else '-')].append(btc if key in ('btc','fear') else excess)
        if row['asset']!='-':
            diff = forward(row['asset'])-btc
            buckets['rotation'].append(diff)
            buckets[row['asset']].append(diff)
    return {k:[len(a),round(mean(a)*100,4),sum(x>0 for x in a)] for k,a in buckets.items()}


def main():
    data = panel()
    result,rows = simulate(data)
    report = {'base':result,'diagnostics':diagnostics(data,rows),
              'transitions':Counter(a['phase']+'>'+b['phase'] for a,b in zip(rows,rows[1:])),
              'weeks':Counter(r['phase'] for r in rows)}
    for mode in ('full','hold','sma','breadth'):
        for bp in (7,14):
            report[mode+str(bp)] = simulate(data,mode,bp)[0]
    for mode in ('full','sma'):
        report[mode+'Tuesday14'] = simulate(data,mode,14,1)[0]
    for k in COINS[1:]:
        report['rankOnlyOmit'+k] = simulate(data,omit=k,keep_breadth=True)[0]
        report['omit'+k] = simulate(data,omit=k)[0]
    report['sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(Path('data').glob('*.csv'))}
    for key in ('fear','positive99','beat99'):
        values = [r[key] for r in rows]
        report['sha256'][key] = hashlib.sha256(json.dumps(values).encode()).hexdigest()
        report['coverage_'+key] = len(values)-values.count(None)
    with open('weeks.csv','w',newline='') as file:
        writer = csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    Path('report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

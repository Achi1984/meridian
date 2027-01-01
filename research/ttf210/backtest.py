"""Research protocol #3879. Execute from research/ttf210."""
from datetime import date
from selection import *
from hourly import required
from study import START, rebalance
from run import summary
import zipfile,io,hashlib
from datetime import datetime,timezone
from statistics import mean

MODES = ('base','five','top','protect')


def market(choices):
    Path('hour').mkdir(exist_ok=True)
    jobs = set(required())
    for (t,_),(_,winner) in choices.items():
        if winner:
            for day in DAYS[t-8:t+9]:
                jobs.add((winner[2],str(day)[:7]))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        quotes = {key:v for m in pool.map(fetch,sorted(jobs)) for key,v in m.items()}
    for k,m in jobs:
        path = Path('hour',k+'USDT-1h-'+m+'.zip')
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            bars = csv.reader(io.StringIO(z.read(path.stem+'.csv').decode()))
            for r in bars:
                if r[0].isdigit():
                    t = int(r[0])
                    stamp = datetime.fromtimestamp(t/(1e6 if t>=10**15 else 1e3),timezone.utc)
                    if stamp.hour==23:
                        quotes[k,stamp.date(),24] = float(r[4])
    return quotes


def ages(phases):
    age = 0
    for p in phases:
        age = age+1 if p=='bull' else 0
        yield age


def decide(winner,anchor):
    if not winner:
        return 'BTC','no_edge'
    if anchor is None:
        return 'BTC','missing'
    if not (0<anchor<math.inf and .9*winner[4]<=anchor<=1.1*winner[4]):
        return 'BTC','mismatch'
    return winner[2],'eligible'


def plans(inputs,choices,q):
    original,hot,phases,bear,_ = inputs
    weeks = list(csv.DictReader(Path('../ttf90/weekly.csv').read_text().splitlines()))
    age = list(ages([phases[t] for t in MON]))
    orders = {m:{} for m in MODES}
    log = []
    for j,(t,r) in enumerate(zip(MON,weeks,strict=True)):
        if r['monday']!=str(DAYS[t]):
            raise ValueError('calendar')
        warn = float(r['btc7'])>0 and int(r['positive'])<int(r['previous'])
        row = dict(day=r['monday'],phase=phases[t],age=age[j],positive=r['positive'],warning=warn,
                   next_bull=int(age[j+1]>0) if j+1<len(MON) else None)
        for label,fixed in [('five',True),('top',False)]:
            n,win = choices.get((t,fixed),(0,None))
            anchor = q.get((win[2],DAYS[t-8],24)) if win else None
            coin,reason = decide(win,anchor)
            for name,val in dict(count=n,leader=win[2] if win else '',id=win[3] if win else '',
                                 usd=win[4] if win else '',usdt=anchor,coin=coin if age[j] else '',
                                 reason=reason if age[j] else '').items():
                row[label+'_'+name] = val
        for mode in MODES:
            w = original[t].copy()
            if age[j] and mode!='base':
                k = row['five_coin' if mode=='five' else 'top_coin']
                w = {'BTC':1} if k=='BTC' else {'BTC':.5,k:.5}
            factor = 0 if bear[t] else .5 if hot[t] else 1.
            if mode=='protect' and warn:
                factor *= .5
            orders[mode][t] = {k:v*factor for k,v in w.items() if factor}
        log.append(row)
    return orders,log


def replay(d,orders,div,log,q,bp,lag,hour,protect):
    fee = bp/10000
    units = {}
    cash,cost = 1000.,0.
    cuts = extra = 0
    curve,weekly,pnl = [],[],Counter()
    for i in range(START,len(DAYS)):
        t,day = i-lag,DAYS[i]
        before = units.copy()
        active = set(before)|set(orders.get(t,{}))
        op = {}
        for k in sorted(active):
            if k in d:
                op[k] = d[k][i][0]
                if hour:
                    if q[k,day,0]!=op[k]:
                        raise ValueError((k,day))
                    op[k] = q[k,day,1]
            else:
                op[k] = q[k,day,hour]
            if not 0<op[k]<math.inf:
                raise ValueError('missing execution')
        old = {k:before.get(k,0)*p for k,p in op.items()}
        if t in orders:
            weekly.append(cash+sum(old.values()))
            w = orders[t]
            net,turn = rebalance(old,cash,w,fee)
            cost += fee*turn
            cash = net*(1-sum(w.values()))
            units = {k:v*net/op[k] for k,v in w.items()}
            cut = False
            extra += int(protect and log[len(weekly)-1]['warning'] and bool(w))
        elif units and not cut:
            if div[t]:
                cuts += 1
                cut = True
                proceeds = .5*sum(old.values())
                cash += proceeds*(1-fee)
                cost += proceeds*fee
                units = {k:u*.5 for k,u in units.items()}
        value = cash
        for k in op:
            prev = (d[k][i-1][1] if k in d else q[k,DAYS[i-1],24]) if k in before else op[k]
            close = (d[k][i][1] if k in d else q[k,day,24]) if k in units else op[k]
            if not 0<close<math.inf:
                raise ValueError('missing close')
            u = units.get(k,0)
            value += u*close
            pnl[k] += before.get(k,0)*(op[k]-prev)+u*(close-op[k])
            if i==len(DAYS)-1:
                value -= u*close*fee
                cost += u*close*fee
        if cash < -1e-8 or abs(value-(1000+sum(pnl.values())-cost))>1e-6:
            raise ValueError(day)
        curve.append(value)
    weekly.append(curve[-1])
    returns = [b/a-1 for a,b in zip(weekly,weekly[1:])]
    return dict(**summary(curve,cost),cuts=cuts,extra=extra,
                gross={k:round(v,3) for k,v in pnl.items()}),returns,curve


def concentration(returns,n):
    drop = sorted([x for x in returns if x>0],reverse=True)[:n]
    return 1000*math.prod(1+x for x in returns)/math.prod(1+x for x in drop)


def diagnose(log):
    out = {}
    groups = {'early':lambda r:1<=r['age']<=4,'late':lambda r:r['age']>=5,
              'starts':lambda r:r['age']==1,'false':lambda r:r['age']==1 and not r['next_bull'],
              'continues':lambda r:r['age']==1 and r['next_bull']}
    for name,pred in groups.items():
        a = [r for r in log if r['next_bull'] is not None and pred(r)]
        out[name] = dict(n=len(a),ended=sum(not r['next_bull'] for r in a),
                         breadth=mean(float(r['positive']) for r in a),
                         avg_pp={m:100*mean(r[m] for r in a) for m in MODES},
                         wins={m:sum(r[m]>0 for r in a) for m in MODES})
    return out


def main():
    Path('cmc').mkdir(exist_ok=True)
    d = e.panel()
    from replay import check_inputs
    check_inputs(d)
    inputs = e.prepare(d)
    current = lists()
    choices = picks(current,inputs)
    q = market(choices)
    orders,log = plans(inputs,choices,q)
    ref = json.loads((ROOT/'ttf150/results.json').read_text())
    out,curves = {},{}
    for key,bp,lag,hour in [('7bp_lag0',7,0,0),('21bp_lag0',21,0,0),
                            ('21bp_hour',21,0,1),('21bp_lag1',21,1,0)]:
        out[key] = {}
        for m in MODES:
            r,w,c = replay(d,orders[m],inputs[4],log,q,bp,lag,hour,m=='protect')
            if m=='base' and any(r[k]!=ref[key]['bear'][k] for k in ('end','dd','years','cost')):
                raise ValueError(('TTF135 drift',key,r))
            if bp==7:
                curves[m] = c
                for row,x in zip(log,w,strict=True):
                    row[m] = x
                r['without2024'] = round(c[-1]*c[DAYS.index(date(2023,12,31))-START]/c[DAYS.index(date(2024,12,31))-START],2)
                r['without_top'] = {n:round(concentration(w,n),2) for n in (1,3,5)}
                r['best'] = sorted(zip(w,[x['day'] for x in log]),reverse=True)[:5]
            out[key][m] = r
    out['quality'] = diagnose(log)
    out['coverage'] = Counter(r['top_reason'] for r in log if r['age'])
    with open('weekly.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=log[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(log)
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*MODES])
        for i,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(curves[m][i],7) for m in MODES]])
    out['journal_hashes'] = {name:hashlib.sha256(Path(name).read_bytes()).hexdigest()
                             for name in ('weekly.csv','daily.csv')}
    Path('results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

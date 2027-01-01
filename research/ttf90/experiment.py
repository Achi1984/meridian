"""Fixed TTF61–90 protocol #3820. Run in research/ttf90."""
import csv, json, hashlib, sys, math, re
from datetime import timedelta, datetime, timezone
from pathlib import Path
from statistics import mean, stdev
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'ttf60'),str(ROOT/'ttf30')]
from study import panel, signal, targets, rebalance, COINS, MON, START, DAYS
from run import summary, impact, prepare, long_run
from sources import snapshot
from futures import pull
from fetch import collect

MODES = ('base','breadth','rotate','vol','joint','half','matched','funding')


def archive(day):
    count,_ = snapshot(day)
    html = Path('cmc',day.strftime('%Y%m%d')).read_text()
    props = json.loads(re.search('id="__NEXT_DATA__".*?>(.*?)</script>',html)[1])['props']
    rows = json.JSONDecoder().raw_decode(props['initialState'].split('"listingHistorical":{"data":')[1])[0][:100]
    return count,rows[0]['quote']['USD']['percentChange7d'],{r['id'] for r in rows}


def warning(btc,now,before):
    if not math.isfinite(btc) or not 0<=now<=99 or not 0<=before<=99:
        raise ValueError('breadth')
    return btc>0 and now<before


def returns(d,i,w):
    return [sum(weight*(d[k][j][1]/d[k][j-1][1]-1) for k,weight in w.items())
            for j in range(i-28,i)]


def scale(values):
    if len(values)!=28 or not all(math.isfinite(x) and x>=-1 for x in values):
        raise ValueError('portfolio returns')
    vol = stdev(values)*math.sqrt(365)
    return min(1.,.2/vol) if vol else 1.


def metrics():
    # 21 funding slots ending Saturday 16 UTC. OI observed at 23:55 UTC.
    t0 = int(datetime(2021,12,26,tzinfo=timezone.utc).timestamp()*1000)
    rows = pull(('fundingRate','2021-12'))
    with open('data/fundingRate.csv') as file:
        rows.extend((int(t),float(h),float(r)) for t,h,r in csv.reader(file))
    rates = [r for t,h,r in rows if t>=t0]
    for j,(t,h,r) in enumerate(x for x in rows if x[0]>=t0):
        if not (0<=t-t0-28800000*j<1000 and h==8 and math.isfinite(r)):
            raise ValueError('funding gap')
    if len(rates)<21*len(MON):
        raise ValueError('funding history')
    return [sum(rates[21*j:21*j+21]) for j in range(len(MON))]


def build(d):
    rates = metrics()
    prior,_,ids = archive(DAYS[MON[0]-15])
    rows = {}
    for j,i in enumerate(MON):
        sunday = DAYS[i-8]
        now,btc,new = archive(sunday)
        w = targets(signal(d,i),'full')
        sat = DAYS[i-2]
        try:
            a,b = collect(sat-timedelta(days=7)),collect(sat)
            change = None if a is None or b is None else b/a-1
        except (ValueError,FileNotFoundError):
            change = None
        rows[i] = dict(monday=str(DAYS[i]),snapshot=str(sunday),positive=now,
                       previous=prior,replaced=len(new-ids),btc7=btc,
                       breadth=warning(btc,now,prior),fund7=rates[j],oi7=change,
                       funding=None if change is None else rates[j]>0 and change>0,
                       vol=scale(returns(d,i,w)),w=w)
        prior,ids = now,new
    return rows


def weights(r,mode,matched):
    w = r['w']
    if mode=='rotate' and r['breadth']:
        return {'BTC':sum(w.values())} if w else {}
    f = {'half':.5,'matched':matched}.get(mode,1.)
    if mode in ('breadth','joint') and r['breadth']:
        f *= .5
    if mode in ('vol','joint'):
        f *= r['vol']
    if mode=='funding' and r['funding']:
        f *= .5
    return {k:x*f for k,x in w.items()}


def simulate(d,plan,bp,lag):
    fee = bp/10000
    cash,cost = 1000.,0.
    units = dict.fromkeys(COINS,0.)
    weekly,curve = [],[]
    for i in range(START,len(DAYS)):
        if i-lag in plan:
            w = plan[i-lag]
            old = {k:u*d[k][i][0] for k,u in units.items()}
            weekly.append(cash+sum(old.values()))
            net,turn = rebalance(old,cash,w,fee)
            cost += fee*turn
            cash = net*(1-sum(w.values()))
            units = {k:net*w.get(k,0)/d[k][i][0] for k in COINS}
        value = sum(u*d[k][i][1] for k,u in units.items())
        if i==len(DAYS)-1:
            cost += value*fee
            value *= 1-fee
        curve.append(cash+value)
    weekly.append(curve[-1])
    out = summary(curve,cost)
    out['mean_target'] = round(mean(sum(w.values()) for w in plan.values()),6)
    return out,[b/a-1 for a,b in zip(weekly,weekly[1:])]


def main():
    d = panel()
    old = json.loads((ROOT/'ttf60/results.json').read_text())
    for name,digest in old['hashes'].items():
        if name.endswith('.hl') or name in ('fundingRate.csv',*[k+'.csv' for k in COINS]):
            if hashlib.sha256(Path('data',name).read_bytes()).hexdigest()!=digest:
                raise ValueError(name)
    inputs = prepare(d)
    rows = build(d)
    active = [r for r in rows.values() if r['w']]
    ratio = sum(sum(weights(r,'breadth',1).values()) for r in active)/sum(sum(r['w'].values()) for r in active)
    missing = sum(r['funding'] is None for r in rows.values())
    report = dict(weeks=len(rows),active=len(active),alerts=sum(r['breadth'] for r in rows.values()),
                  exposed_alerts=sum(r['breadth'] for r in active),oi_missing=missing,
                  funding_alerts=sum(r['funding'] is True for r in active),matched_scale=ratio)
    for bp,lag in [(7,0),(21,0),(21,1)]:
        key = f'{bp}bp_lag{lag}'
        block = report[key] = {}
        for mode in MODES:
            if mode=='funding' and missing:
                continue
            plan = {i:weights(r,mode,ratio) for i,r in rows.items()}
            result,weekly = simulate(d,plan,bp,lag)
            if mode=='base':
                base = weekly
            if bp==7:
                for r,x in zip(rows.values(),weekly,strict=True):
                    r[mode+'_ret'] = x
            block[mode] = dict(**result,impact=impact(base,weekly))
        result,weekly,_ = long_run(d,inputs,'div',bp,lag)
        block['ttf40'] = dict(**result,impact=impact(base,weekly))
        if bp==7:
            for m,ref in [('ttf40','div'),('base','base')]:
                if any(block[m][k]!=old[key][ref][k] for k in ('end','dd','years','cost')):
                    raise ValueError('baseline drift')
    with open('weekly.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=rows[MON[0]],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows.values())
    report['journal_sha256'] = hashlib.sha256(Path('weekly.csv').read_bytes()).hexdigest()
    Path('results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

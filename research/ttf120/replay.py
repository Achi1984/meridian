"""Research only. Calendar indices denote scheduled Monday or daily decisions."""
from pathlib import Path
import sys, csv, json, math, hashlib, ast
from collections import Counter
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'ttf60'),str(ROOT/'ttf30')]
from study import panel, signal, targets, rebalance, COINS, MON, START, DAYS
from run import summary, impact
from inputs120 import series, WEEKS, LAST

MODES = ['base','ttf40','ttf70','combined','daily','alt','both','restore']


def buy(cash,price,fee):
    return cash/(price*(1+fee))


def action(state,div,hot,restore):
    if state=='open' and div and hot:
        return 'cut'
    if restore and state=='cut' and not div and not hot:
        return 'back'
    return state


def breadth(d):
    counts = {t:signal(d,t)[1] for t in range(START-7,len(DAYS))}
    return {t:d['BTC'][t-1][1]>d['BTC'][t-8][1] and counts[t]<counts[t-7]
            for t in range(START,len(DAYS))}


def simulate(d,plan,div,alerts,mode,bp,lag):
    fee = bp/10000
    units = dict.fromkeys(COINS,0.)
    cash,cost = 1000.,0.
    curve,weekly,events = [],[],Counter()
    state = 'open'
    reserved = {}
    journal = []
    for i in range(START,len(DAYS)):
        t = i-lag
        op = {k:d[k][i][0] for k in COINS}
        old = {k:u*op[k] for k,u in units.items()}
        if t in plan:
            w = plan[t].copy()
            weekly.append(cash+sum(old.values()))
            reserved = {}
            state = 'open'
            if w:
                hot = alerts['BTC',DAYS[t]]
                if mode in ('ttf70','combined','daily','alt'):
                    for k in w:
                        warn = alerts[k,DAYS[t]] if mode=='alt' else hot
                        if warn:
                            w[k] *= .5
                            events['weekly_'+k] += 1
                    if mode=='daily' and hot:
                        state = 'cut'
                if mode in ('both','restore') and div[t] and hot:
                    state = 'cut'
                    events['both'] += 1
                    w = {k:v*.5 for k,v in w.items()}
            net,turn = rebalance(old,cash,w,fee)
            cost += turn*fee
            cash = net*(1-sum(w.values()))
            units = {k:net*w.get(k,0)/op[k] for k in COINS}
            if mode=='restore' and state=='cut':
                reserved = {k:net*v for k,v in w.items()}
        elif any(units.values()):
            hot = alerts['BTC',DAYS[t]] if mode in ('daily','both','restore') else False
            before = state
            if mode in ('ttf40','combined','daily') and state=='open':
                if (hot if mode=='daily' else div[t]):
                    state = 'cut'
            if mode in ('both','restore'):
                state = action(state,div[t],hot,mode=='restore')
            if state!=before and state=='cut':
                events['both' if mode in ('both','restore') else 'midweek'] += 1
                for k,v in old.items():
                    if v:
                        units[k] *= .5
                        reserved[k] = .5*v*(1-fee)
                        cash += reserved[k]
                        cost += .5*v*fee
            if state!=before and state=='back':
                events['restored'] += 1
                for k,v in reserved.items():
                    qty = buy(v,op[k],fee)
                    journal.append((str(DAYS[i]),k,v,op[k],bp,qty))
                    units[k] += qty
                    cash -= v
                    cost += qty*op[k]*fee
                reserved = {}
        if cash < -1e-8:
            raise ValueError('negative cash')
        value = sum(u*d[k][i][1] for k,u in units.items())
        if i==len(DAYS)-1:
            cost += value*fee
            value *= 1-fee
        curve.append(cash+value)
    weekly.append(curve[-1])
    return dict(**summary(curve,cost),events=dict(events)),[b/a-1 for a,b in zip(weekly,weekly[1:])],journal


def check_inputs(d):
    old = json.loads((ROOT/'ttf60/results.json').read_text())
    for k in COINS:
        if hashlib.sha256(Path('data',k+'.csv').read_bytes()).hexdigest()!=old['hashes'][k+'.csv']:
            raise ValueError(k)
    prior = json.loads((ROOT/'ttf90/results.json').read_text())
    if hashlib.sha256((ROOT/'ttf90/weekly.csv').read_bytes()).hexdigest()!=prior['journal_sha256']:
        raise ValueError('journal')
    plan = {t:targets(signal(d,t),'full') for t in MON}
    for t,r in zip(MON,WEEKS,strict=True):
        if str(DAYS[t])!=r['monday'] or plan[t]!=ast.literal_eval(r['w']):
            raise ValueError(t)
    return prior,plan


def evaluate(d,plan,div,alerts,prior):
    report,journal,buys = {},[dict(day=str(DAYS[t])) for t in MON],[]
    holes = [t for t in MON if plan[t] and any(('BTC',DAYS[j]) not in alerts
             for j in range(t,min(t+7,len(DAYS))))]
    valid = {t:({} if t in holes else w) for t,w in plan.items()}
    report['excluded'] = [str(DAYS[t]) for t in holes]
    for bp,lag in [(7,0),(21,0),(21,1)]:
        key = f'{bp}bp_lag{lag}'
        block = report[key] = {}
        for mode in ['base','ttf40','ttf70','combined','alt','paired_base','paired_combined','daily','both','restore']:
            paired = mode in ('paired_base','paired_combined','daily','both','restore')
            r,w,log = simulate(d,valid if paired else plan,div,alerts,mode.removeprefix('paired_'),bp,lag)
            if mode in ('base','paired_base'):
                base = w
            if mode in ('base','ttf40','ttf70'):
                ref = prior[key]['funding' if mode=='ttf70' else mode]
                if any(r[k]!=ref[k] for k in ('end','years','dd','cost')):
                    raise ValueError((mode,key,r))
            block[mode] = dict(**r,impact=impact(base,w))
            if bp==7:
                for row,x in zip(journal,w,strict=True):
                    row[mode] = x
            buys.extend(log)
    return report,journal,buys


def main():
    d = panel()
    prior,plan = check_inputs(d)
    div = breadth(d)
    panel120,errors = series()
    alerts = {p:f>0 and x>0 for p,(f,x) in panel120.items()}
    for t,r in zip(MON,WEEKS,strict=True):
        if plan[t]:
            f,x = panel120['BTC',DAYS[t]]
            if abs(f-float(r['fund7']))>1e-12 or abs(x-float(r['oi7']))>1e-12:
                raise ValueError(('TTF70 input drift',t))
    report,journal,buys = evaluate(d,plan,div,alerts,prior)
    by_coin = {}
    for k in COINS[1:]:
        idx = [j for j,t in enumerate(MON) if k in plan[t]]
        by_coin[k] = dict(weeks=len(idx),warn=sum(alerts[k,DAYS[MON[j]]] for j in idx),
                          different=sum(alerts[k,DAYS[MON[j]]]!=alerts['BTC',DAYS[MON[j]]] for j in idx),
                          delta_pp=round(100*sum(journal[j]['alt']-journal[j]['ttf70'] for j in idx),4))
    report['missing'] = errors
    report['by_coin'] = by_coin
    report['coverage'] = dict(Counter(k for k,day in panel120))
    with open('alerts.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['decision','coin','fund7','oi7','divergence'])
        for (k,day),(rate,oi) in sorted(panel120.items()):
            writer.writerow([day,k,rate,oi,int(div[(day-DAYS[0]).days])])
    with open('weekly.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=journal[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(journal)
    with open('buys.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['day','coin','cash','open','bp','qty'])
        writer.writerows(buys)
    report['sha256'] = {name:hashlib.sha256(Path(name).read_bytes()).hexdigest()
                        for name in ['alerts.csv','weekly.csv','buys.csv']}
    Path('results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

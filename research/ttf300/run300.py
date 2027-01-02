"""Fixed plan #3931. Run in research/ttf300."""
from rules import *
import csv,hashlib
from collections import Counter
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'ttf180'))
from experiment180 import engine,substitute,setup,panel,MON,START,DAYS,TRANSFER


def prepare(d,inputs,mode):
    plan,hot,phases,bear,div = inputs
    flags = div.copy()
    for m in MON:
        if not plan[m] or bear[m]:
            continue
        alt = next((k for k in plan[m] if k!='BTC'),None)
        for t in range(m+1,min(m+7,len(DAYS))):
            flags[t] = div[t] or extra(mode,d,m,t,alt)
    return plan,hot,phases,bear,flags


def weeks(d,inputs,rows,legs,lag):
    plan,hot,phases,bear,div = inputs
    opening = {}
    for day,coin,before,after,prev,op,close,fees,net in legs:
        opening[day] = opening.get(day,0.)+before*(op-prev)
    bounds = []
    data = []
    for m in MON:
        idx = m+lag-START
        day = rows[idx]['day']
        bounds.append(rows[idx-1]['equity']+opening.get(day,0.))
        cut = next((r['day'] for r in rows[idx:idx+7] if 'cut' in r['event']),None)
        data.append(dict(monday=str(DAYS[m]),active=bool(plan[m] and not bear[m]),phase=phases[m],
                         efficiency=features(d['BTC'],m)['eff'],cut=cut))
    bounds.append(rows[-1]['equity'])
    for row,a,b in zip(data,bounds,bounds[1:]):
        row['ret'] = b/a-1
    return data


def compare(w,base):
    diffs = [(x['ret']-y['ret'],y['ret']) for x,y in zip(w,base,strict=True) if x['cut']!=y['cut']]
    return dict(changed=len(diffs),better=sum(x>1e-10 for x,_ in diffs),
                worse=sum(x< -1e-10 for x,_ in diffs),
                saved_loss_pp=round(100*sum(min(-b,max(0.,x)) for x,b in diffs if b<0),3),
                missed_gain_pp=round(100*sum(min(b,max(0.,-x)) for x,b in diffs if b>0),3))


def stats(w):
    out = {}
    for key,pos in [('positive',True),('nonpositive',False)]:
        vals = [r['ret'] for r in w if r['active'] and (r['efficiency']>0)==pos]
        out[key] = dict(n=len(vals),wins=sum(x>0 for x in vals),avg_pct=100*mean(vals) if vals else None)
    return out


def main():
    old = json.loads((ROOT/'ttf180/results.json').read_text())
    for k in set(COINS+TRANSFER):
        path = Path('data',k+'.csv')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=old['sha256'][str(path)]:
            raise ValueError(k)
    original = panel()
    a = engine.prepare(original)
    other = substitute(original)
    b = setup(other,a[1],a[3])
    report,curves,journal = {},{},[]
    for name,d,inputs in [('original',original,a),('transfer',other,b)]:
        report[name] = {}
        for bp,lag in [(7,0),(21,0),(21,1)]:
            key = f'{bp}bp_lag{lag}'
            block = report[name][key] = {}
            for mode in MODES:
                config = prepare(d,inputs,mode)
                result,rows,legs = engine.replay(d,config,'bear',bp,lag)
                w = weeks(d,inputs,rows,legs,lag)
                if mode=='base':
                    control = old[name][key]['base']
                    if any(result[k]!=control[k] for k in ('end','dd','years','cost')):
                        raise ValueError(('reference mismatch',name,key,result))
                    base = w
                result.update(compare(w,base))
                if bp==7:
                    result['efficiency'] = stats(w)
                    result['without_top3'] = round(1000*math.prod(sorted([1+x['ret'] for x in w])[:-3]),2)
                    curves[name+'_'+mode] = [r['equity'] for r in rows]
                    journal.extend(dict(panel=name,mode=mode,**r) for r in w)
                block[mode] = result
    with open('weekly.csv','w') as f:
        writer = csv.DictWriter(f,fieldnames=journal[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(journal)
    with open('daily.csv','w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['date',*curves])
        for j,day in enumerate(DAYS[START:]):
            writer.writerow([day,*[round(x[j],7) for x in curves.values()]])
    report['hashes'] = {p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
                        for p in ('rules.py','run300.py','weekly.csv','daily.csv')}
    Path('results.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()

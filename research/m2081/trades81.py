"""M20.81–85. Group partial sales by actual entry; no double counting."""
import csv,math,sys
from collections import defaultdict
from pathlib import Path
from statistics import mean,median
from hashlib import sha256
import risk51
from engine import B,day,save

SHA='fe6f51a88fa10d3c5017a8bff12fd156d81bd492ca845b84946d15ff9e655e94'

def read(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=SHA:
        raise ValueError('baseline changed')
    with open(path) as f:
        return [r for r in csv.DictReader(f) if r['base']==B]


def trades(root,rows):
    groups=defaultdict(list)
    for r in rows:
        key=r['era'],int(r['bp']),r['sleeve'],r['symbol'],int(r['entry'])
        groups[key].append(r)
    for (era,bp,leg,coin,t),sales in sorted(groups.items()):
        costs=funding=size=net=0.
        exits=set()
        for r in sales:
            end=int(r['exit'])
            qty=float(r['size'])
            if end in exits or bp not in (7,14):
                raise ValueError('repeated or invalid sale')
            exits.add(end)
            prices,rates=risk51.path(root,era,coin,t,end)
            _,pnl,c,f=list(risk51.mark(prices,rates,t,end,qty,bp,set()))[-1]
            if abs(pnl-float(r['pnl']))>1e-6:
                raise ValueError('mismatch')
            net+=float(r['pnl'])
            costs+=c
            funding+=f
            size+=qty
        yield dict(era=era,bp=bp,leg=leg,symbol=coin,entry=t,year=day(t).year,last_exit=max(exits),
                   sales=len(sales),size=size,gross=net+costs-funding,cost=costs,funding=funding,
                   net=net,net_bp=10000*net/size,outcome='win' if net>0 else 'loss' if net<0 else 'flat')


def stats(values):
    wins=[v for v in values if v>0]
    losses=[v for v in values if v<0]
    return (len(wins),len(losses),len(values)-len(wins)-len(losses),
            math.fsum(wins),math.fsum(losses),math.fsum(values))


def describe(rows):
    groups=defaultdict(list)
    for r in rows:
        for field in ('all','leg','symbol','year'):
            groups[r['era'],r['bp'],field,r.get(field,'all')].append(r)
    for k,g in sorted(groups.items()):
        n=len(g)
        w,l,z,p,m,net=stats([r['net'] for r in g])
        yield dict(era=k[0],bp=k[1],by=k[2],group=k[3],entries=n,wins=w,losses=l,flat=z,
                   win_pct=100*w/n,avg_win=p/w if w else None,avg_loss=m/l if l else None,
                   avg_net_bp=mean(r['net_bp'] for r in g),median_net_bp=median(r['net_bp'] for r in g),
                   gross=sum(r['gross'] for r in g),cost=sum(r['cost'] for r in g),
                   funding=sum(r['funding'] for r in g),net=net)


def rounded(rows):
    return [{k:round(v,7) if isinstance(v,float) else v for k,v in r.items()} for r in rows]


if __name__=='__main__':
    root,source,out=map(Path,sys.argv[1:])
    rows=list(trades(root,read(source)))
    save(out/'entries.csv',rows)
    save(out/'overview.csv',rounded(describe(rows)))

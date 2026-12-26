"""M19.176. Attribute unchanged long-account positions by entry phase and market."""
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from history import guard
from phase130 import LABELS
from short125 import DAY, DIGEST, END, NAMES, START, STEP
from study175 import ledger, PERIODS, write
from weeks import summarize


def panels(root):
    guard(END)
    digest = sha256()
    data = {}
    grid = list(range(START,END,STEP))
    for coin in NAMES:
        folder = 'm193' if coin=='ETH' else 'm195transfer'
        raw = (root/folder/f'{coin}.json').read_bytes()
        digest.update(raw)
        product = json.loads(raw)
        bars = product['bars']
        rates = {int(k):v for k,v in product['rates'].items()}
        if [b['time'] for b in bars]!=grid or sorted(rates)!=grid[::32]:
            raise ValueError('incomplete panel')
        data[coin] = {b['time']:b['open'] for b in bars},rates
    if digest.hexdigest()!=DIGEST:
        raise ValueError('archive mismatch')
    return data


def explain(j,phase,market,bp):
    t,end = j['entry'],j['exit']
    guard(end)
    if not (START<=t<end<END and end-t==DAY and t%DAY==STEP and bp in (7,14)):
        raise ValueError('daily window')
    prices,rates = market[j['symbol']]
    x,y = prices[t],prices[end]
    qty = j['size']/x
    price = qty*(y-x)
    fees = -qty*(x+y)*bp/10000
    events = [at for at in rates if t<at<=end]
    if len(events)!=3:
        raise ValueError('funding coverage')
    funding = -qty*math.fsum(prices[at]*rates[at] for at in events)
    if not math.isclose(price+fees+funding,j['pnl'],abs_tol=1e-7,rel_tol=0):
        raise ValueError('cash flow discrepancy')
    return dict(entry=t,exit=end,symbol=j['symbol'],phase=phase[t//DAY*DAY],
                size=j['size'],entry_px=x,exit_px=y,price=price,fees=fees,
                funding=funding,net=j['pnl'])


def metrics(rows):
    stats = summarize([(r['exit'],r['net']) for r in rows],set())
    wins = sorted((r['net'] for r in rows if r['net']>0),reverse=True)
    total = stats['total']
    return dict(n=len(rows),wins=len(wins),weeks=stats['weeks'],
                price=math.fsum(r['price'] for r in rows),
                fees=math.fsum(r['fees'] for r in rows),
                funding=math.fsum(r['funding'] for r in rows),net=total,
                dd_pct=stats['dd_pct'],ex5=stats['own'],
                ex1=total-math.fsum(wins[:1]),ex3=total-math.fsum(wins[:3]))


def run(root,longs,phase):
    guard()
    market = panels(Path(root))
    with Path(__file__).with_name('scores175.csv').open() as source:
        refs = {(r['period'],int(r['bp'])):r for r in csv.DictReader(source) if r['mode']=='long'}
    out,detail = [],[]
    for period,start,stop in PERIODS:
        window = [r for r in longs if start<=r[0]<r[1]<stop]
        for bp in (7,14):
            _,journal,_,_ = ledger({'long':window},{},bp,'long')
            rows = [explain(j,phase,market,bp) for j in journal]
            base = metrics(rows)
            ref = refs[period,bp]
            for key in ('n','weeks','net','dd_pct','ex5'):
                if abs(base[key]-float(ref[key]))>1e-6:
                    raise ValueError(('M19.175 mismatch',period,bp,key))
            if bp==14 and len(period)==4:
                detail.extend(dict(period=period,bp=bp,**r) for r in rows)
            out.append(dict(period=period,bp=bp,scope='all',group='all',**base))
            for scope,names in [('phase',LABELS),('symbol',NAMES)]:
                batches = {name:[r for r in rows if r[scope]==name] for name in names}
                if sum(map(len,batches.values()))!=len(rows):
                    raise ValueError('incomplete partition')
                for name,batch in batches.items():
                    out.append(dict(period=period,bp=bp,scope=scope,group=name,**metrics(batch)))
    write('breakdown180.csv',out)
    write('trades180.csv',detail)
    return out,detail


if __name__=='__main__':
    from phase130 import phases
    from daily175 import signals
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')
    run(folder,signals(folder)[0],phases(folder))

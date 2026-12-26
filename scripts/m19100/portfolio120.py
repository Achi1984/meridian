"""M19.119/120. Causal budgeting, realized PnL only, offline."""
from collections import defaultdict
import csv
from datetime import datetime, timezone
import math
from pathlib import Path
from statistics import correlation, stdev
import sys

from history import guard, M
from weeks import summarize, top5, weekly, prepare

DAY = 1440*M
WEEK = 7*DAY
MON = 4*DAY
START = 1704067200000
END = 1797811200000
RESET = 1767225600000
PEERS = ('ADA','DOGE','ETH','SOL','XRP')


def monday(ts):
    return (ts-MON)//WEEK*WEEK+MON


def weights(a,b):
    if len(a)!=len(b) or any(type(x) not in (int,float) or not math.isfinite(x) for x in [*a,*b]):
        raise ValueError('weekly observations')
    a,b = a[-13:],b[-13:]
    if len(a)<13 or min(a)==max(a) or min(b)==max(b):
        return .5,.5
    x,y = stdev(a),stdev(b)
    share = max(.25,min(.75,y/(x+y)))
    size = .5 if correlation(a,b)>.5 else 1.
    return size*share,size*(1-share)


def btc(path):
    import numpy as np
    guard(END)
    with np.load(path,allow_pickle=False) as data:
        if not np.array_equal(data['time'],np.arange(START,END,15*M)):
            raise ValueError('BTC grid')
        if not all(np.isfinite(data[k]).all() and (data[k]>0).all() for k in ('open','close','volume')):
            raise ValueError('BTC values')
        bars = {int(t):(float(o),float(c)) for t,o,c in zip(data['time'],data['open'],data['close'])}
    trades = []
    for t in range(START+WEEK,END,WEEK):
        if bars[t-15*M][1] <= bars[t-WEEK][0]:
            continue
        entry,exit_at = t+15*M,min(t+WEEK+15*M,END-15*M)
        ratio = bars[exit_at][0]/bars[entry][0]
        trades.append((entry,exit_at,*[ratio-1-(1+ratio)*bp/10000 for bp in (7,14)]))
    return trades


def algo(items,start):
    out = []
    free = start
    for t,x,_,end,units in items:
        if t>=start and t+5*M>=free and end<END:
            out.append((t+5*M,end,units[7]/x,units[14]/x,x))
            free = end
    return out


def simulate(streams,bp,start,dynamic=False):
    """Split by source, then equally inside the peer group. Sell before buy."""
    guard(start)
    if not streams or bp not in (7,14):
        raise ValueError('configuration')
    peers = len(streams)-int('ALGO' in streams)
    both = 'ALGO' in streams and peers>0
    events = defaultdict(list)
    for name,rows in streams.items():
        prev = 0
        for row in rows:
            t,end,r7,r14 = row[:4]
            guard(end)
            if not (0 <= prev <= t < end and math.isfinite(r7) and math.isfinite(r14)):
                raise ValueError('trade grid')
            prev = end
            if t>=start:
                events[t].append((name,end,r7 if bp==7 else r14,row[4] if len(row)>4 else None))
                events[end]
    trades,audit = [],[]
    held = {}
    equity = 1000.
    # Reference sleeves use constant unit notionals, unaffected by portfolio decisions.
    reference = [defaultdict(float),defaultdict(float)]
    fee = bp/10000
    for t in sorted(events):
        for name,(end,reserved,pnl,r) in list(held.items()):
            if end==t:
                side = int(name!='ALGO')
                reference[side][monday(t)] += r/(peers if side else 1)
                if reserved>0:
                    equity += pnl
                    trades.append((end,pnl))
                del held[name]
        if not events[t]:
            continue
        wa,wb = (.5,.5) if both else ((1.,0.) if not peers else (0.,1.))
        if both and dynamic and monday(t)-13*WEEK>=start:
            window = range(monday(t)-13*WEEK,monday(t),WEEK)
            wa,wb = weights(*[[ref[w] for w in window] for ref in reference])
        capital = min(1000.,equity)
        if capital<=0:
            raise ValueError('insolvent')
        for name,end,r,price in sorted(events[t]):
            is_a = name=='ALGO'
            target = (wa if is_a else wb)*capital
            used = math.fsum(v[1] for n,v in held.items() if (n=='ALGO')==is_a)
            total = math.fsum(v[1] for v in held.values())
            budget = max(0.,min(target/(1 if is_a else peers),target-used,capital*(wa+wb)-total))
            notional = budget/(1+fee)
            if price is not None:
                notional = math.floor(notional/price/10)*10*price
            held[name] = (end,notional*(1+fee),notional*r,r)
            if notional>0:
                audit.append(dict(entry=t,exit=end,name=name,notional=notional,wa=wa,wb=wb,equity=equity))
    if held:
        raise ValueError('unclosed')
    return trades,audit


def dependence(base,other,start):
    ga,gb = weekly(base),weekly(other)
    weeks = [datetime.fromtimestamp(t/1000,timezone.utc).isocalendar()[:2]
             for t in range(monday(start),END,WEEK)]
    a,b = [[g.get(w,0.) for w in weeks] for g in (ga,gb)]
    def corr(pairs):
        if len(pairs)<3 or any(len(set(v))<2 for v in zip(*pairs)):
            return None
        return correlation(*zip(*pairs))
    joint = [(x,y) for x,y in zip(a,b) if x and y]
    return dict(corr_calendar=corr(list(zip(a,b))),joint_weeks=len(joint),corr_joint=corr(joint),
                top_overlap=len(set(top5(ga)) & set(top5(gb))),
                loss_weeks=sum(x<0 for x in a),hedged=sum(x<0 and y>0 for x,y in zip(a,b)),
                both_negative=sum(x<0 and y<0 for x,y in zip(a,b)),
                peer_in_losses=math.fsum(y for x,y in zip(a,b) if x<0))


def run(root):
    import transfer120
    items = prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')
    sources = transfer120.streams(root)
    trend = btc(root/'m193/BTC_spot.npz')
    from pairs120 import pairs
    reversal = pairs(root,PEERS,START,END)
    scores,relations = [],[]
    for start in (START,RESET):
        for bp in (7,14):
            for rule in ('OI','Adaptive'):
                single = {'ALGO':algo(items[rule],start)}
                base,_ = simulate(single,bp,start)
                omit = top5(weekly(base))
                info = dict(period='2024-26' if start==START else '2026',bp=bp,rule=rule)
                def record(name,trades,audit):
                    s = summarize(trades,omit)
                    scores.append(dict(**info,model=name,n=s['n'],weeks=s['weeks'],net=s['total'],
                                       ex5=s['own'],ex_algo5=s['common'],dd_pct=s['dd_pct'],
                                       half_entries=sum(x['wa']+x['wb']<.75 for x in audit)))
                record('ALGO',base,[])
                trades,audit = simulate({**single,'cash':[]},bp,start)
                record('Cash_equal',trades,audit)
                for k in PEERS:
                    trades,audit = simulate({k:sources[k+'_Control']},bp,start)
                    record(k+'_Control',trades,audit)
                basket = {k:sources[k+'_'+rule] for k in PEERS}
                for label,group in [('Pair',{'Pair':reversal}),('BTC',{'BTC':trend}),('Basket',basket)]+[(k,{k:v}) for k,v in basket.items()]:
                    trades,audit = simulate(group,bp,start)
                    record(label,trades,audit)
                    relations.append(dict(**info,peer=label,**dependence(base,trades,start)))
                    if label in ('BTC','Basket','Pair'):
                        for dynamic in (False,True):
                            trades,audit = simulate({**single,**group},bp,start,dynamic)
                            record(label+('_risk' if dynamic else '_equal'),trades,audit)
    for row in scores:
        base = next(x for x in scores if x['model']=='ALGO' and
                    all(row[k]==x[k] for k in ('rule','period','bp')))
        row['pass_period'] = bool(row['ex5'] is not None and row['ex5']>max(0,base['ex5'])
                                  and row['ex_algo5']>0 and row['dd_pct']<=base['dd_pct']
                                  and row['net']>=.9*base['net'])
    return scores,relations


def write(path,rows):
    with open(path,'w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    scores,rel = run(Path(sys.argv[1]))
    write('portfolio120.csv',scores)
    write('dependence120.csv',rel)

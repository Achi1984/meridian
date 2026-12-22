"""Attribution in terminal USD. Requires frozen hold_steps/steps.py from #2264."""
import csv
import hashlib
import json
import math
import sys
import zipfile
from itertools import groupby

from steps import START, DIGEST, policy, account


def phase(bars, i):
    closes = [b[2] for b in bars[i-200:i]]
    trough = min(range(180,200), key=closes.__getitem__)
    if (closes[-1] >= 1.10*closes[trough]
            and closes[trough] <= .9*max(closes[140:trough])):
        return 'recovery'
    avg = math.fsum(closes)/200
    return 'bull' if closes[-1]>1.02*avg else 'bear' if closes[-1]<.98*avg else 'flat'


def attribution(bars, first, end, goals, rate):
    if goals[first] != 1:
        raise ValueError('initial full exposure required for this decomposition')
    cash, qty = 0., START/(bars[first][1]*(1+rate))
    terminal = bars[end-1][2]*(1-rate)
    events = [i for i in range(first+1,end) if goals[i]!=goals[i-1]]
    rows = []
    episode = 0
    for i,j in zip(events,events[1:]+[end]):
        date,px,_ = bars[i]
        target = goals[i]
        if goals[i-1]==1:
            episode += 1
        holding = qty*px
        gap = (cash+holding)*target-holding
        trade = gap/(1+math.copysign(rate*target,gap))
        fee = rate*abs(trade)
        cash -= trade+fee
        qty += trade/px
        if target == 1:
            if abs(cash) > 1e-7:
                raise ArithmeticError('residual cash')
            cash = 0.
        finish = bars[j][1] if j<end else bars[end-1][2]
        # Cash relative to holding, expressed in asset units then terminal net USD.
        effect = cash*(1/finish-1/px)*terminal
        # Uninvested cash avoids the last sale fee when an episode stays open.
        if j == end:
            effect += cash*rate
        fee_end = fee/px*terminal
        rows.append(dict(episode=episode,date=date,until=bars[min(j,end-1)][0],
                         end_price='open' if j<end else 'close',
                         before=goals[i-1],target=target,phase=phase(bars,i),
                         price=px,finish=finish,trade=trade,cash=cash,fee=fee,
                         cash_effect=effect,fee_end=fee_end,net=effect-fee_end))
    return rows


def summary(bars,first,end,goals,rate):
    panel = bars[first:end]
    rows = attribution(bars,first,end,goals,rate)
    active = account(panel,goals[first:end],rate)
    hold = account(panel,[1.]*len(panel),rate)
    episodes = [math.fsum(t['net'] for t in items)
                for _,items in groupby(rows,key=lambda t:t['episode'])]
    delta = active['net']-hold['net']
    if abs(math.fsum(episodes)-delta)>1e-7 or len(rows)!=active['changes']:
        raise ArithmeticError('reconciliation failed')
    result = dict(count=len(episodes),changes=len(rows),
                  positive=math.fsum(max(e,0) for e in episodes),
                  negative=math.fsum(min(e,0) for e in episodes),
                  net=active['net'],hold=hold['net'],delta=delta,
                  dd=active['dd'],cost=active['cost'])
    for p in ('bear','bull','flat','recovery'):
        result[p] = math.fsum(t['net'] for t in rows if t['phase']==p)
    return rows,result


def panels(path):
    with zipfile.ZipFile(path) as archive:
        raw = archive.read('inputs.json')
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('wrong source')
    data = json.loads(raw)
    for symbol in ('BTC-USD','QQQ','ETH-USD','GLD'):
        bars = data[symbol]
        for year in (2018,2022):
            if symbol=='ETH-USD' and year==2018:
                continue
            ids = [i for i,b in enumerate(bars) if year<=int(b[0][:4])<year+4]
            for mult in (1,2):
                rate = mult*(.0025 if symbol.endswith('-USD') else .001)
                yield dict(symbol=symbol,year=year,mult=mult),bars,ids[0],ids[-1]+1,rate


def write(name,rows):
    with open(name+'.csv','w',newline='') as out:
        writer = csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    totals,ledger = [],[]
    for key,bars,f,e,rate in panels(sys.argv[1]):
        rows,stats = summary(bars,f,e,policy(bars),rate)
        totals.append(dict(**key,**stats))
        ledger.extend(dict(**key,**r) for r in rows)
    write('episodes',totals)
    write('events',ledger)

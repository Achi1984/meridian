"""WT151–180. Fixed, per-market, single-position audit."""
import sys,json
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('wt150','wt120','wt90','wt60','wt36','wt30','')]
import transfer,extension,book
from extra import stamp,BAR,DAY
from study120 import emit,flags,cascade
from execution import trade
from wt36 import fill

def select(rows,gate=True):
    free=0
    for r in rows:
        if r['t']>=free and (not gate or r['btc']>r['prior']):
            free=r['exit']+BAR
            yield r

def month(task):
    s,y,m=task
    origin=stamp(y,m)-DAY
    try:
        data=extension.load(y,m) if s=='extra' else transfer.load(task)
    except Exception as e:
        return [],{'error':repr(e)}
    bars,btc,oi,rates,gaps=[data[x] for x in ('bars','btc','oi','rates','gaps')]
    result=[]
    c=Counter()
    for k,events in sorted(data['events'].items()):
        d=cascade(events)
        if not d: continue
        assert 96<=k<192
        c['burst']+=1
        j=k+2
        if not oi.get(k) or not oi.get(k+1):
            c['no_oi']+=1
            continue
        if not bars[k] or not bars[k+1]:
            c['no_flow']+=1
            continue
        if not all(flags(d,*bars[k][4:6],*bars[k+1][4:6],oi[k],oi[k+1])): continue
        if not all(b and b[4] for b in (btc[j-1],btc[j-97])):
            c['no_btc']+=1
            continue
        end=next((i for i in range(j,len(bars)) if bars[i] is None),len(bars))
        if end==j:
            c['no_entry']+=1
            continue
        last,status,r,z=trade(bars,rates,gaps,j,end,d)
        p=bars[j][0]
        if status=='end' and end<len(bars):
            status,r,z='missing',None,None
        q=None
        if r is not None:
            q,reason=fill(bars[last][:5],p,d,last==len(bars)-1)
            assert reason==status
        carry=[(bars[i][0],rates[i]) for i in sorted(rates) if j<i<=last]
        result.append(dict(t=origin+j*BAR,exit=origin+last*BAR,d=d,btc=btc[j-1][3],
                           prior=btc[j-97][3],p=p,q=q,carry=carry,status=status,r=r,z=z))
        c[status]+=1
    return result,dict(c,failures=data.get('failures',{}))

def main(s):
    dates=([(2021,m) for m in range(1,13)]+[(2026,12)] if s=='extra' else
           [(y,m) for y in range(2022,2027) for m in range(1,13)
            if (y,m)<(2026,12) and (s!='WLD' or (y,m)>=(2023,8))])
    rows=[]
    cover={}
    with ThreadPoolExecutor(5) as pool:
        for ym,(batch,c) in zip(dates,pool.map(month,[(s,*x) for x in dates])):
            print('COVER180',s,ym,c,flush=True)
            cover['%04d-%02d'%ym]=c
            rows.extend(batch)
    emit(s+'.json',json.dumps([cover,rows],separators=(',',':')))
    if s=='SOL':
        money=150
        entries=[]
        for r in select(rows):
            entries.append((r['t'],r['d'],money*2/3/r['p']))
            money*=1+(r['r'] or 0)
        emit('book.json',json.dumps(book.check(entries)))
if __name__=='__main__':
    main(sys.argv[1])

"""Fixed WT91–120 design. Bars indexed at open in UTC."""
import csv, json, sys, gzip, hashlib, base64
from bisect import bisect_left
from collections import Counter
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt60'))
from signals import cascade
from replay import summary
from execution import trade, fills

HEADER='group period rule candidates blocked excluded misses trades wins end dd_pct stress minus3'.split()


def flags(d,v0,buy0,v1,buy1,oi0,oi1):
    falling=bool(oi0 and oi1 and 0<oi1<oi0)
    if any(v is None or b is None or not 0<=b<=v or not v>0
           for v,b in [(v0,buy0),(v1,buy1)]):
        return falling,False
    a,b,c,e=map(lambda x: Decimal(str(x)),(v0,buy0,v1,buy1))
    return falling,d*(2*b-a)>0 and d*(e*a-b*c)<0


def crowded(d,j,times,rates,gaps):
    pos=bisect_left(times,j)-1
    if pos<90 or any(times[pos-90]<=t<j for t in gaps):
        return None
    tail=sorted(abs(rates[t]) for t in times[pos-90:pos])
    return -d*rates[times[pos]]>0 and abs(rates[times[pos]])>=tail[80]


def events_for(s,data,rates,gaps,oi,events,first,end,audit):
    bars=data[s]
    times=sorted(rates[s])
    counts=Counter()
    for k,events_in_bar in sorted(events[s].items()):
        if not first<=k<end-2:
            continue
        d=cascade(events_in_bar)
        if not d:
            continue
        counts['burst']+=1
        j=k+2
        args=(d,*bars[k][4:6],*bars[k+1][4:6],oi[s].get(k),oi[s].get(k+1))
        fell,faded=flags(*args)
        if args[-1] is None or args[-2] is None:
            counts['missing_oi']+=1
        if not args[1] or not args[3]:
            counts['no_volume']+=1
            continue
        tags={'base'}
        if fell:
            tags.add('oi')
        if faded:
            tags.add('fade')
        if fell and faded:
            tags.add('primary')
            def change(x):
                return data[x][j-1][3]/data[x][j-97][3]-1
            if -d*(change(s)-(change('BTC')+change('ETH'))/2)>0:
                tags.add('relative')
            paid=crowded(d,j,times,rates[s],gaps[s])
            if paid is None:
                counts['missing_history']+=1
            if paid:
                tags.add('funding')
        prices=(-d,bars[j-1][3],*bars[j][:3])
        audit.append([s,j,*args,fell,faded,*prices[1:],fills(*prices)])
        counts.update(tags)
        yield j,s,-d,tags
    print('COVER120',s,dict(counts),flush=True)


def evaluate(items,data,rates,gaps,start,end,ways):
    trades={w:[] for w in ways}
    free=start
    excluded=blocked=0
    misses=Counter()
    for j,s,d,_ in items:
        if j<free:
            blocked+=1
            continue
        outcomes={w:trade(data[s],rates[s],gaps[s],j,end,-d if w=='follow' else d,w=='limit')
                  for w in ways}
        free=1+max(x[0] for x in outcomes.values())
        if any(x[1]=='missing' for x in outcomes.values()):
            excluded+=1
            continue
        for w,(_,reason,r,stress) in outcomes.items():
            if reason=='miss':
                misses[w]+=1
            else:
                trades[w].append((j//96,r,stress,0,0))
    return {w:[len(items),blocked,excluded,misses[w],*summary(seq)[:6]] for w,seq in trades.items()}


def emit(name,payload):
    raw=payload.encode()
    print('DIGEST120',name,hashlib.sha256(raw).hexdigest())
    Path(name).write_bytes(raw)
    packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    for i in range(0,len(packed),3000):
        print('ZIP120',name,i,packed[i:i+3000])


def main():
    from archive import get,index,stamp,COUNT
    data,rates,gaps,oi,events=get()
    audit=[]
    first=index(stamp(2022,1))
    end=COUNT
    book=sorted([item for s in ('SOL','ALGO')
                 for item in events_for(s,data,rates,gaps,oi,events,first,end,audit)],
                key=lambda x:(x[0],x[1]!='SOL'))
    periods=[('all',first,end)]+[(str(y),index(stamp(y,1)),min(end,index(stamp(y+1,1))))
                                for y in range(2022,2027)]
    rows=[]
    for group in ('SOL','ALGO','both'):
        for period,a,z in periods:
            pool=[x for x in book if x[0]>=a and x[0]<z and group in (x[1],'both')]
            for tag in ['base','oi','fade','primary','relative','funding']:
                items=[x for x in pool if tag in x[3]]
                plans=[('active',)]
                if tag=='primary':
                    plans+=[('follow',),('limit',),('active','follow'),('active','limit')]
                for ways in plans:
                    comparison=evaluate(items,data,rates,gaps,a,z,ways)
                    for w,m in comparison.items():
                        key=tag+'_'+w if len(ways)==1 else 'pair_'+ways[-1]+'_'+w
                        rows.append([group,period,key,*m])
    emit('results.csv',''.join(','.join(map(str,row))+'\n' for row in [HEADER]+rows))
    emit('inputs.json',json.dumps(audit,separators=(',',':'),allow_nan=False))


if __name__=='__main__':
    main()

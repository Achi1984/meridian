"""Signal time is the index of the first executable open."""
from collections import defaultdict, deque
from bisect import bisect_left


def cascade(events):
    sides=set()
    for d in (-1,1):
        window=deque()
        for t in sorted({t for t,side in events if side==d}):
            while window and t-window[0]>=60:
                window.popleft()
            window.append(t)
            if len(window)>=3:
                sides.add(d)
                break
    return next(iter(sides)) if len(sides)==1 else 0


def failure(closes,low,high,direction):
    return next((k for k,c in enumerate(closes[:4],1) if low<=c<=high),None)


def regime(i,d,btc,rates,times,gaps,oi):
    pos=bisect_left(times,i)-1
    if pos<0 or any(times[pos]<g<i for g in gaps):
        return False
    return (d*(btc[i-1][3]-btc[i-97][3])>0 and
            d*rates[times[pos]]<0 and i-1 in oi and i-5 in oi and oi[i-1]<oi[i-5])


def candidates(symbol,data,rates,gaps,oi,events):
    bars,btc=data[symbol],data['BTC']
    times=sorted(rates[symbol])
    clusters={k:cascade(v) for k,v in events[symbol].items()}
    output=defaultdict(list)
    for k,side in clusters.items():
        if side and 96<=k<len(bars)-1:
            output['burst'].append((k+1,0,symbol,k,-side,0,float('inf')))
    for k in range(96,len(bars)-1):
        v=bars[k][4]
        total=bars[k-1][4]+bars[k-2][4]
        if total<=0 or v<1.25*total:
            continue
        low=min(b[2] for b in bars[k-20:k])
        high=max(b[1] for b in bars[k-20:k])
        d=int(bars[k][3]>high)-int(bars[k][3]<low)
        if not d or d*(btc[k][3]-btc[k-4][3])<=0:
            continue
        output['base'].append((k+1,-2*v/total,symbol,k,d,low,high))
        offset=failure([x[3] for x in bars[k+1:k+5]],low,high,d)
        if not offset or k+offset+1>=len(bars):
            continue
        i=k+offset+1
        item=(i,-2*v/total,symbol,k,-d,low,high)
        output['fade'].append(item)
        if clusters.get(k)==d:
            output['joint'].append(item)
        if regime(i,-d,btc,rates[symbol],times,gaps[symbol],oi[symbol]):
            output['regime'].append(item)
    return output

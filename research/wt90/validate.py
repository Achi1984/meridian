"""Frozen earlier replay. No threshold selection or live connectivity."""
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
from math import prod
import sys,csv,json,base64,gzip,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'wt60'))
from replay import settle,summary
from signals import candidates

HEADER='arm period signals blocked missing trades wins balance dd stress minus3 max_streak loss_pct'.split()


def streak(returns):
    length=maxlen=0
    run=worst=1.
    for r in returns:
        if r>=0:
            length,run=0,1.
        else:
            length+=1
            run*=1+r
            maxlen=max(maxlen,length)
            worst=min(worst,run)
    return maxlen,1-worst


def replay(arm,period,book,data,rates,gaps,start,end):
    valid=sorted([item for s in book if arm in ('both',s)
                  for item in book[s] if start<=item[0]<end],
                 key=lambda x:(x[0],x[2],x[1],x[3]))
    free=start
    trades=[]
    audit=[]
    missing=0
    for item in valid:
        j,_,s,_,d,*_=item
        if j<free:
            continue
        way='plain' if s=='ALGO' else 'follow'
        last,r=settle(data,rates,gaps,item,end,way)
        free=last+1
        if r is None or any(not data[s][t][4] for t in range(j,last+1)):
            missing+=1
            continue
        trades.append(r)
        if period=='all':
            from wt36 import fill
            side=d if s=='ALGO' else -d
            p=data[s][j][0]
            q,reason=fill(data[s][last][:5],p,side,last==end-1)
            carry=[(data[s][t][0],rates[s][t]) for t in range(j+1,last+1) if t in rates[s]]
            btc=data['BTC'][j-1][3]-data['BTC'][j-97][3]
            audit.append([s,j,last,side,p,q,carry,r[1],r[2],(btc>0)-(btc<0),reason])
    metrics=summary(trades)[:6]
    n,loss=streak(x[1] for x in trades)
    return [arm,period,len(valid),len(valid)-missing-len(trades),missing,*metrics,n,round(100*loss,4)],audit


def dump(name,content):
    raw=content.encode()
    print('HASH90',name,hashlib.sha256(raw).hexdigest())
    packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    for i in range(0,len(packed),3000):
        print('DATA90',name,i,packed[i:i+3000])
    Path(name).write_bytes(raw)


def main():
    from history import get,START,END,BAR,stamp
    data,rates,gaps,oi,events=get()
    import bench
    def idx(t):
        return (t-START)//BAR
    first=idx(stamp(2022,1))
    end=idx(END)
    assert first>=97 and end==len(data['BTC'])
    bench.run(data,rates,gaps,first,end)
    a=candidates('ALGO',data,rates,gaps,oi,events)
    b=candidates('SOL',data,rates,gaps,oi,events)
    book={'ALGO':a['regime'],'SOL':b['burst']}
    periods=[('all',first,end)]+[(str(y),idx(stamp(y,1)),min(end,idx(stamp(y+1,1)))) for y in range(2022,2026)]
    rows=[]
    tape={}
    for period,start,stop in periods:
        fades=[x[0] for x in a['fade'] if start<=x[0]<stop]
        covered=sum(i-1 in oi['ALGO'] and i-5 in oi['ALGO'] for i in fades)
        print('OI90',period,covered,len(fades))
        for arm in ['ALGO','SOL','both']:
            row,audit=replay(arm,period,book,data,rates,gaps,start,stop)
            print('ROW90',','.join(map(str,row)),flush=True)
            rows.append(row)
            if period=='all':
                tape[arm]=audit
    with open('results.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([HEADER]+rows)
    dump('replay.json',json.dumps(tape,separators=(',',':'),allow_nan=False))


if __name__=='__main__':
    main()

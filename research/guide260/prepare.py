"""Reconstruct BTC20 ALGO slots and transfer the WLD baseline to Binance."""
import csv,json
from statistics import median
from fetch260 import utc


def trade(name,start,end,side,a,b,carry):
    assert a>0 and b>0 and end>start
    return dict(name=name,start=start,end=end,side=side,entry=a,exit=b,funding=carry)


def flags(btc,y):
    marks={}
    state=0
    for i,(ts,px) in enumerate(btc):
        if ts>=utc(y-1,12):
            hist=[p for _,p in btc[i-20:i]]
            state=int(px>max(hist))-int(px<min(hist)) or state
            marks[ts]=state
    return marks


def algo(bars,rates,btc,y,hold):
    n=hold//15
    ready=0
    for i in range(97,len(bars)-n-2):
        t,a,*_=bars[i]
        if t<utc(y) or t<ready:
            continue
        _,o,h,l,c,v=bars[i-1]
        if (h>=1.02*bars[i-4][1] and c<o and c<=.995*h and
                v>=1.5*median(b[5] for b in bars[i-97:i-1])):
            ready=t+hold*60
            if min(b[5] for b in bars[i-97:i])<=0 or btc[(t-1)//86400*86400]!=1:
                continue
            assert bars[i][5]>0 and bars[i+n][5]>0
            cost=sum(rates.get(b[0],0)*b[1] for b in bars[i+1:i+n+1])
            yield trade('A'+str(hold),t,ready,1,a,bars[i+n][1],-cost)


def wld(bars,rates,y):
    side=signal=0
    for i,(t,o,h,l,c,v) in enumerate(bars):
        if t<utc(y):
            continue
        same=side==signal
        if side:
            carry-=side*rates.get(t,0)*o
            px=None
            if side*(o-stop)<=0:
                px=o
            elif side*(o-target)>=0:
                px=target
            elif signal==-side or t-start>=86400:
                px=o
            if px is not None:
                yield trade('WLD',start,t,side,a,px,carry)
                side=0
        if signal and not same:
            assert not side
            a,start,side,carry=o,t,signal,0.
            stop,target=o*(1-.02*side),o*(1+.06*side)
        if side:
            adverse,fav=(l,h) if side==1 else (h,l)
            if side*(adverse-stop)<=0 or side*(fav-target)>=0 or i==len(bars)-1:
                px=stop if side*(adverse-stop)<=0 else target if side*(fav-target)>=0 else c
                yield trade('WLD',start,t+1800,side,a,px,carry)
                side=0
        hist=bars[i-48:i]
        signal=int(c>max(b[2] for b in hist))-int(c<min(b[3] for b in hist))


def main():
    pins={}
    with open('entries.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames='name start end side entry exit funding'.split(),lineterminator='\n')
        out.writeheader()
        for y in range(2024,2027):
            with open('part'+str(y)) as src:
                raw=json.load(src)
            for s,(bars,rates,hashes) in raw.items():
                pins.update(hashes)
                raw[s]=(bars,{int(t):r for t,r in rates.items()})
            btc=flags(raw['BTC'][0],y)
            for hold in (120,240):
                out.writerows(algo(*raw['ALGO'],btc,y,hold))
            out.writerows(wld(*raw['WLD'],y))
    with open('pins.json','w') as f:
        json.dump(pins,f,sort_keys=True,indent=1)


if __name__=='__main__':
    main()

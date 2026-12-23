"""Public OKX data prior to the five #2319 paper signals. No account access."""
import json
import math
import time
from datetime import datetime, timezone
from statistics import median
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BAR=900000
DAY=96*BAR
CASES={'ALGO':[1797931800000,1797956100000,1797972300000],
       'ENA':[1797979500000], 'ICP':[1797979500000]}


def fetch(endpoint,symbol,**params):
    url='https://www.okx.com/api/v5/'+endpoint+'?'+urlencode(dict(instId=symbol,**params))
    for pause in (.3,1,2):
        time.sleep(pause)
        try:
            with urlopen(Request(url,headers={'User-Agent':'Meridian-research/1'}),timeout=10) as f:
                obj=json.load(f)
            if obj['code']=='0' and obj['data']:
                return obj['data']
        except (OSError,ValueError,KeyError):
            continue
    return []


def bars(sym,t,bar='15m'):
    items=fetch('market/history-candles',sym,bar=bar,limit=100,after=t)
    return {int(r[0]):r for r in items if len(r)>=9 and r[8]=='1' and int(r[0])<t}


def metrics(sym,t):
    b=bars(sym,t)
    x=[b[t-j*BAR] for j in range(97,0,-1)]
    a=x[-1]
    op,hi,_,close,vol=map(float,a[1:6])
    ratio=vol/median(float(r[5]) for r in x[:-1])
    return dict(signal=hi>=1.02*float(x[-4][1]) and close<op and close<=.995*hi and ratio>=1.5,
                volume_ratio=ratio,turnover24_usdt=sum(float(r[7]) for r in x[-96:]),
                ret24=close/float(x[-96][1])-1,ret15=close/op-1,
                acceleration=close/op-float(x[-2][4])/float(x[-2][1]))


def funding(sym,t):
    data=fetch('public/funding-rate-history',sym,after=t,limit=10)
    ts,rate=max((int(r['fundingTime']),float(r['realizedRate'])) for r in data
                if r['instId']==sym and t-32*BAR<=int(r['fundingTime'])<t)
    return dict(funding_time=ts,funding_rate=rate)


def oi(sym,t):
    data=fetch('rubik/stat/contracts/open-interest-history',sym,period='5m',
               begin=t-6*BAR,end=t-BAR,limit=50)
    series={int(r[0]):float(r[1]) for r in data}
    return dict(oi1h=series[t-BAR]/series[t-5*BAR]-1)


def collect():
    day=min(CASES['ALGO'])//DAY*DAY
    assert all(t//DAY*DAY==day for times in CASES.values() for t in times)
    daily=bars('BTC-USDT-SWAP',day,'1Dutc')
    results=[]
    for name,times in CASES.items():
        sym=name+'-USDT-SWAP'
        for t in times:
            item=dict(symbol=sym,at=t,utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),missing=[])
            for fn in (metrics,oi,funding):
                try:
                    out=fn(sym,t)
                    if not all(map(math.isfinite,out.values())):
                        raise ValueError
                    item.update(out)
                except (KeyError,ValueError,TypeError,IndexError,ArithmeticError):
                    item['missing'].append(fn.__name__)
            try:
                btc=metrics('BTC-USDT-SWAP',t)
                item['btc_ret24']=btc['ret24']
                item['relative24']=item['ret24']-btc['ret24']
            except (KeyError,ValueError,TypeError,IndexError,ArithmeticError):
                item['missing'].append('relative24')
            try:
                item['btc30']=float(daily[day-DAY][1])/float(daily[day-31*DAY][1])-1
            except (KeyError,ValueError,TypeError,IndexError,ArithmeticError):
                item['missing'].append('btc30')
            results.append(item)
    return results


if __name__=='__main__':
    print(json.dumps(collect(),allow_nan=False,indent=2))

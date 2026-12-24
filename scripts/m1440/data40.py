"""Offline loader for the frozen market sets in #2426."""
from datetime import datetime,timezone
from math import isfinite
import calendar,zipfile
from archive import MONTHS as EARLY,COINS as NEW
LATE=[f'{y}-{m:02}' for y in (2025,2026) for m in range(1,13) if (y,m)<(2026,12)]
OLD='ALGO ENA ICP ETC LTC SOL XRP DOGE LINK ADA AVAX WLD'.split()
BAR=900000


def rows(root,coin,m,kind):
    if not ((m in EARLY and coin in NEW+['BTC']) or (m in LATE and coin in OLD+['BTC'])):
        raise ValueError('scope')
    if kind not in ('15m','fundingRate'):
        raise ValueError('kind')
    with zipfile.ZipFile(root/f'{coin}USDT-{kind}-{m}.zip') as z:
        for line in z.read(z.namelist()[0]).decode('utf-8-sig').splitlines():
            if line and line[0].isdigit():
                yield line.split(',')


def load(root,c,m):
    year,month=map(int,m.split('-'))
    start=int(datetime(year,month,1,tzinfo=timezone.utc).timestamp()*1000)
    count=calendar.monthrange(year,month)[1]*96
    bars=[]; quotes=[]
    for r in rows(root,c,m,'15m'):
        o,h,l,x,v=map(float,r[1:6])
        if (int(r[0])!=start+len(bars)*BAR or not 0<l<=min(o,x)<=max(o,x)<=h
                or not isfinite(h) or not 0<=v<float('inf')):
            raise ValueError('bar')
        bars.append((o,h,l,x,v))
        quotes.append(float(r[7]))
    if len(bars)!=count:
        raise ValueError('incomplete bars')
    rates={}
    if c!='BTC':
        last=None
        for r in rows(root,c,m,'fundingRate'):
            t,interval,rate=int(r[0]),int(r[1]),float(r[2])
            i=(t-start)//BAR
            if (not 0<=i<count or i%4 or i in rates or interval not in (1,2,4,8)
                    or not isfinite(rate) or (last is not None and not 0<i-last<=32)):
                raise ValueError('funding')
            if last is not None and i-last!=4*interval:
                # Missing or ambiguous settlement. Never treat as zero.
                rates[last+4*interval]=None
            rates[i]=rate
            last=i
        if not rates or min(rates)>=32 or count-max(rates)>32:
            raise ValueError('funding edge')
    return start,bars,rates,quotes

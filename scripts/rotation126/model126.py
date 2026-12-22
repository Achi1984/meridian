"""Signal t uses closes up to t-1. Research entries no earlier than t+1."""
from statistics import median
from bar120 import DAY,month,frame,names

def indicator(closes,caps,mood,t,prev,week):
    row=frame(closes,names(caps,t),t,prev)
    p=closes['BTC']
    e=closes['ETH']
    try:
        ratio=100*((e[t-DAY]/p[t-DAY])/(e[t-31*DAY]/p[t-31*DAY])-1)
    except (KeyError,ZeroDivisionError): ratio=None
    k=month(t)
    dom=caps.get(k,{}).get('dom100')
    old=caps.get(month(k-DAY),{}).get('dom100')
    change=dom-old if None not in (dom,old) else None
    rotation=row['beat_btc90']
    season='unknown' if rotation is None else 'alts' if rotation>=75 else 'btc' if rotation<=25 else 'mixed'
    shift=None
    if week and week['day']==t-7*DAY and None not in (week['above50'],row['above50']):
        shift=round(row['above50']-week['above50'],2)
    # Divergence is a watch condition, never a claim that a low has been reached.
    watch=bool(row['btc30'] is not None and row['btc30']<0 and shift is not None and shift>=10
               and ratio is not None and ratio>0 and rotation is not None and rotation>=50)
    row.update(ethbtc30=ratio,dom100=dom,dom_change=change,season=season,
               fear=mood.get(t-DAY),breadth7=shift,watch=watch)
    return row

def breakout(bars,t):
    # Two successive weekly lows plus volume confirmation of a ten-day breakout.
    try: a=[bars[t-i*DAY] for i in range(1,22)]
    except KeyError: return 0
    if a[0][4]<max(10000000,1.3*median(x[4] for x in a[1:])): return 0
    if a[0][3]>max(x[1] for x in a[1:11]) and min(x[2] for x in a[1:8])>min(x[2] for x in a[8:15]): return 1
    if a[0][3]<min(x[2] for x in a[1:11]) and max(x[1] for x in a[1:8])<max(x[1] for x in a[8:15]): return -1
    return 0

def allow(rule,b,side):
    if rule=='long': return side==1
    if rule=='short': return side==-1
    if rule=='both': return True
    if rule=='switch': return (side==1 and b['phase']=='bull') or (side==-1 and b['phase']=='bear')
    if side!=1: return False
    if rule=='bull': return b['phase']=='bull'
    if rule=='early': return b['watch']
    if rule=='fear': return b['fear'] is not None and b['fear']<25
    if rule=='rotation': return b['dom_change'] is not None and b['dom_change']<0 and b['ethbtc30'] is not None and b['ethbtc30']>0
    if rule=='season': return b['season']=='alts'
    if rule=='early_bull': return b['watch'] or b['phase']=='bull'
    raise ValueError(rule)

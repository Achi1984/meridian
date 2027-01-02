"""TTF271–300 closed-bar logic. No account or network access."""
import sys,math,json
from datetime import date,timedelta
from pathlib import Path
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'ttf30'))
from study import COINS, signal, targets

MODES = ('base','profit','joint')


def efficiency(closes):
    if len(closes)!=15 or not all(0<x<math.inf for x in closes):
        raise ValueError('15 positive closes required')
    length = sum(abs(y-x) for x,y in zip(closes,closes[1:]))
    return (closes[-1]-closes[0])/length if length else 0.


def features(bars,t):
    if t<22 or t>len(bars):
        raise ValueError('history')
    c = [x[1] for x in bars[t-22:t]]
    v = [x[2] for x in bars[t-14:t]]
    if not all(0<x<math.inf for x in v):
        raise ValueError('volume')
    now,prior = efficiency(c[-15:]),efficiency(c[:15])
    return dict(eff=now,prior=prior,exhaust=0<now<prior,
                divergence=c[-1]>c[-8] and sum(v[7:])<sum(v[:7]))


def extra(mode,d,m,t,alt):
    if mode not in MODES or not m<t<=m+6:
        raise ValueError('mode or week')
    btc = d['BTC']
    if mode=='profit':
        f = features(btc,t)
        return btc[t-1][1]>btc[m][0] and f['divergence'] and f['exhaust']
    if mode=='joint' and alt:
        return btc[t-1][1]<btc[m][0] and d[alt][t-1][1]<d[alt][m][0]
    return False


def forward(payload):
    """Pure daily replay. Last supplied UTC day must be yesterday."""
    day = date.fromisoformat(payload['day'])
    dates = payload['dates']
    t = len(dates)
    m = t-day.weekday()
    if m<228 or dates!=[str(day-timedelta(days=t-j)) for j in range(t)]:
        raise ValueError('incomplete or future bars')
    d = payload['bars']
    for k in COINS:
        if len(d[k])!=t or any(len(r)!=3 or not all(0<x<math.inf for x in r) for r in d[k]):
            raise ValueError(k)
    hot = payload['hot']
    if type(hot)!=bool or payload['asof']!=dates[m-2]:
        raise ValueError('weekly funding/OI vintage')
    c = [r[1] for r in d['BTC']]
    sma = mean(c[m-200:m])
    bear = c[m-1]<sma<mean(c[m-228:m-28])
    w = {} if bear else targets(signal(d,m),'full')
    alt = next((k for k in w if k!='BTC'),None)
    result = dict(day=str(day),monday_targets={k:v*(.5 if hot else 1.) for k,v in w.items()},
                  metrics=features(d['BTC'],t),first_cut={})
    for mode in MODES:
        first = None
        for j in range(m+1,t+1):
            div = c[j-1]>c[j-8] and signal(d,j)[1]<signal(d,j-7)[1]
            if w and (div or extra(mode,d,m,j,alt)):
                first = str(day-timedelta(days=t-j))
                break
        result['first_cut'][mode] = first
    return result


if __name__=='__main__':
    print(json.dumps(forward(json.load(sys.stdin)),indent=2))

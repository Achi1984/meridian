"""Fixed protocol #3283. Run offline from this directory."""
import csv, sys, json, hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np

HERE = Path(__file__).resolve().parent
QF = HERE.parent / 'qf'
sys.path.insert(0,str(QF))
from regimes import filter_regimes
from report import read_series
from risk import weekly_risk
from models import models


def load():
    src = HERE/'opens.csv'
    if hashlib.sha256(src.read_bytes()).hexdigest() != '78c11256b52b63cf6d6e240a7689724f232333895a99ad39fa17b638e67a3ba6':
        raise ValueError('snapshot changed')
    with src.open() as f:
        rows = list(csv.DictReader(f))
    times = [datetime.fromisoformat(r['time']) for r in rows]
    if times != [datetime(2023,9,26,tzinfo=timezone.utc)+timedelta(days=i) for i in range(470)]:
        raise ValueError('invalid calendar')
    data = {}
    for symbol in ['BTC','ETH','ALGO','WLD']:
        prices = np.array([float(r[symbol]) for r in rows])
        if not np.all(np.isfinite(prices) & (prices>0)):
            raise ValueError('bad price')
        data[symbol] = prices[1:]/prices[:-1]-1
    return data, np.array([t.year for t in times[61:]])


def forecast(x, btc=None):
    rows = filter_regimes(x)
    g = e = np.mean(x[:60]**2)
    if btc is not None:
        beta = (x[:60]@btc[:60])/(btc[:60]@btc[:60])
        noise = max(1e-12,np.mean((x[:60]-beta*btc[:60])**2))
        p = .25
    base = g
    series = []
    for t in range(60,len(x)):
        y = x[t]
        sd = .03 if np.mean(x[t-20:t]**2) >= .02**2 else .01
        d = dict(hmm=rows[t]['loss'],static=rows[t]['static_loss'],
                 rms20=np.log(sd*np.sqrt(2*np.pi))+.5*(y/sd)**2)
        for label,v in [('garch',g),('ewma',e)]:
            d[label] = (v-y*y)**2
            size = min(1.,.01/np.sqrt(max(v,1e-12)))
            d[label+'_sized_sq'] = (size*y)**2
            d[label+'_weight'] = size
        if btc is not None:
            m = btc[t-60:t]
            roll = (x[t-60:t]@m)/(m@m)
            gap = y-beta*btc[t]
            d.update(kalman=gap**2,rolling=(y-roll*btc[t])**2)
            p += .0001
            gain = p*btc[t]/(noise+p*btc[t]**2)
            beta += gain*gap
            p *= 1-gain*btc[t]
        series.append(d)
        g = .05*base+.05*y*y+.90*g
        e = .06*y*y+.94*e
    return {k:np.array([d[k] for d in series]) for k in series[0]}


def intervals(deltas):
    rng = np.random.default_rng(3261)
    n = len(deltas)
    idx = rng.integers(n,size=10000)
    sums = deltas[idx].copy()
    for _ in range(1,n):
        idx = np.where(rng.random(10000)<1/7,rng.integers(n,size=10000),(idx+1)%n)
        sums += deltas[idx]
    return np.quantile(sums/n,[.025,.975],axis=0).T.tolist()


def summary(s, mask, ci=False):
    out = {'n':int(mask.sum())}
    for key,v in s.items():
        avg = v[mask].mean()
        if key.endswith('_sq'):
            out[key[:-3]+'_rms'] = float(np.sqrt(avg))
        else:
            out[key] = float(avg)
    pairs = [('hmm','static'),('hmm','rms20'),('garch','ewma'),('kalman','rolling')]
    delta = {a+'-'+b:s[a][mask]-s[b][mask] for a,b in pairs if a in s}
    if ci:
        out['paired95'] = dict(zip(delta,intervals(np.column_stack(list(delta.values())))))
    return out


def lag(x,y,k,mask):
    # Evaluate by target return end date. No contemporaneous overlap.
    a,b = x[60-k:len(x)-k][mask],y[60:][mask]
    signed = np.sign(a)*b*10000
    return dict(n=len(a),corr=float(np.corrcoef(a,b)[0,1]),gross_bp=float(signed.mean()),
                after22_bp=float((signed-22*(a!=0)).mean()),
                after44_bp=float((signed-44*(a!=0)).mean()))


def portfolio():
    data = read_series(QF/'weeks.csv')
    net,cost = [np.mean(pair,axis=0) for pair in zip(*data.values())]
    stats = weekly_risk(net,cost)
    for k,x in [('base',net),('double_cost',net-cost),
                ('without_best_five',np.delete(net,np.argsort(-net,kind='stable')[:5]))]:
        curve = np.r_[1.,np.cumprod(1+x)]
        stats[k]['usd'] = float(1000*curve[-1])
        stats[k]['max_dd'] = float(max(1-curve/np.maximum.accumulate(curve)))
    stats['weekly_corr'] = float(np.corrcoef(data['raw'][0],data['residual'][0])[0,1])
    return stats


def build():
    data, years = load()
    btc = data['BTC']
    out = {'portfolio':portfolio(),'periods':{}}
    scores = {k:forecast(x,None if k=='BTC' else btc) for k,x in data.items()}
    for period in ['all',2023,2024,2025]:
        mask = years>0 if period=='all' else years==period
        block = {}
        for k,x in data.items():
            val = summary(scores[k],mask,period=='all')
            if k!='BTC':
                val['lags'] = {name+str(j):lag(a,b,j,mask)
                               for name,a,b in [('BTC_to_asset_',btc,x),('asset_to_BTC_',x,btc)]
                               for j in [1,2]}
            block[k] = val
        out['periods'][str(period)] = block
    return out


if __name__ == '__main__':
    print(json.dumps(build(),indent=2,allow_nan=False))

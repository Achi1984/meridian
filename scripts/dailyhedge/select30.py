"""Reconstruct prior turnover without any current-instrument whitelist."""
import csv
import hashlib
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import sys
from statistics import mean

BLOCKS = [('early',date(2021,12,1),date(2024,1,1)),
          ('late',date(2024,1,1),date(2026,12,1))]
EXCLUDED = set(('BTC ETH BTCDOM DEFI BLUEBIRD FOOTBALL UST USTC USDC TUSD USDE USDP '
                'FDUSD USDS USD1 BUSD DAI FRAX USDD PYUSD RLUSD XAU XAG XPT XPD PAXG XAUT '
                'GOLD SILVER CL BZ WTI BRENT COPPER NATGAS USOIL UKOIL SPX500 NAS100 SPY QQQ '
                'AAPL TSLA GOOGL GOOG MSFT NVDA META PLTR AMZN AMD MSTR COIN INTC HOOD '
                'AVGO ORCL CRCL MU NFLX TSM BABA XOM HYPEINDEX EUR GBP JPY AUD').split())
EXCLUDED.update(Path(__file__).with_name('noncrypto.txt').read_text().split())
DAY = timedelta(days=1)


def dates():
    for block,start,end in BLOCKS:
        d = start
        while d+7*DAY<end:
            yield block,d
            d += 7*DAY


def rank(data,d):
    result = []
    for c,series in data.items():
        if c[:-4] in EXCLUDED:
            continue
        bars = [series.get(d-i*DAY) for i in range(8,1,-1)]
        if all(bars):
            result.append((c,sum(x[2] for x in bars),bars[-1][1]/bars[0][0]-1))
    return sorted(result,key=lambda r:(-r[1],r[0]))[:30]


def slope(data,d,c):
    returns = []
    for j in range(2,47):
        try:
            a,b = [data[k][d-j*DAY][1]/data[k][d-(j+1)*DAY][1]-1 for k in ('BTCUSDT',c)]
        except KeyError:
            continue
        returns.append((a,b))
        if len(returns)==30:
            x,y = map(mean,zip(*returns))
            return sum((u-x)*(v-y) for u,v in returns)/sum((u-x)**2 for u,_ in returns)
    return None


def load():
    data = defaultdict(dict)
    for i in range(8):
        with open(f'days{i}.csv') as f:
            for c,day,o,close,q in csv.reader(f):
                if day=='missing':
                    print('empty',o)
                    continue
                d = date.fromisoformat(day)
                assert d not in data[c] and min(float(o),float(close),float(q))>0
                data[c][d] = float(o),float(close),float(q)
    return data


def prepare(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='5df8d902251a0274c1da6a1bbf050cdd01e9fe9189c19ea373c29d6a823ae4c3'
    with path.open() as f:
        share = {date.fromisoformat(r['day']):r['share'] for r in csv.DictReader(f)}
    data = load()
    btc = data['BTCUSDT']
    with open('ranking.csv','w') as f, open('plan.csv','w') as g:
        out = csv.writer(f,lineterminator='\n')
        jobs = csv.writer(g,lineterminator='\n')
        out.writerow(['day','rank','symbol','volume','change'])
        jobs.writerow('block day weak strong bw bs btc30 dom prior endweak endstrong'.split())
        for block,d in dates():
            top = rank(data,d)
            assert len(top)==30
            for i,(c,v,r) in enumerate(top,1):
                out.writerow([d,i,c,round(v,2),r])
            order = sorted((r,c) for c,v,r in top)
            a,b = order[0][1],order[-1][1]
            regime = btc[d-2*DAY][1]/btc[d-32*DAY][1]-1
            jobs.writerow([block,d,a,b,slope(data,d,a),slope(data,d,b),regime,
                           share.get(d-2*DAY),share.get(d-9*DAY),max(data[a]),max(data[b])])
    with open('coverage.csv','w') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['symbol','first','last','days','excluded'])
        for c,series in sorted(data.items()):
            out.writerow([c,min(series),max(series),len(series),c[:-4] in EXCLUDED])


if __name__=='__main__':
    prepare(Path(sys.argv[1]))

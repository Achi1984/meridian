"""Fixed nominal shadow comparisons; never used to place the main paper entry."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR
import hashlib
import json
from math import fsum
from pathlib import Path
import sys
import zipfile
from zoneinfo import ZoneInfo
from account import signal, BAR, DAY
from exits import simulate

DIGEST='5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'


def alternatives(bars,rates,i,tick):
    result={mode:simulate(bars,rates,i,mode) for mode in ('fixed','be','atr')}
    step=Decimal(str(tick))
    price=float((Decimal(str(bars[i-1]['close']))/step).to_integral_value(rounding=ROUND_FLOOR)*step)
    if 0<bars[i]['low']<price<bars[i]['open']:
        for mode in ('fixed','be','atr'):
            result['maker_'+mode]=simulate(bars,rates,i,mode,price)
    return result


def describe(seq):
    net=fsum(x['net'] for x in seq)
    stress=fsum(x['stress'] for x in seq)
    days=defaultdict(float)
    for x in seq:
        days[x['time']//DAY]+=x['stress']
    return dict(n=len(seq),days=len(days),loss=sum(x['net']<0 for x in seq),
                net=net,stress=stress,ex_best=stress-max((x['stress'] for x in seq),default=0),
                ex_day=stress-max(days.values(),default=0))


def analyze(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('input mismatch')
    rows=[]
    with zipfile.ZipFile(path) as z:
        btc=json.loads(z.read('archive/output/history.json'))['bars']
        coins=json.loads(z.read('alt-results/results.json'))['coverage']
        for c in coins:
            if c['status']!='ok':
                continue
            coin=c['coin']
            raw=json.loads(z.read('alt-results/'+coin+'.json'))
            bars=raw['bars']
            rates={int(k):v for k,v in raw['rates'].items()}
            free=100
            for i in range(100,len(bars)-6):
                if i<free or i<4032<=i+6 or not signal(bars,i):
                    continue
                free=i+4
                t=bars[i]['time']
                ret=btc[i-1]['close']/btc[i-96]['open']-1
                regime='up' if ret>=.01 else 'down' if ret<=-.01 else 'range'
                hour=datetime.fromtimestamp(t/1000,timezone.utc).astimezone(ZoneInfo('Europe/Vienna')).hour
                for mode,x in alternatives(bars,rates,i,raw['tick']).items():
                    rows.append(dict(coin=coin,mode=mode,period='early' if i<4032 else 'late',
                                     regime=regime,hour=hour,time=t,**x))
    return rows


if __name__=='__main__':
    rows=analyze(Path(sys.argv[1]))
    Path('comparisons.json').write_text(json.dumps(rows,allow_nan=False))
    for mode in ('fixed','be','atr','maker_fixed','maker_be','maker_atr'):
        a=[r for r in rows if r['coin']=='ALGO' and r['mode']==mode]
        print(mode,describe(a))

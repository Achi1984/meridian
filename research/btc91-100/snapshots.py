"""Descriptive only. Tardis first-day samples, no extrapolation."""
import csv
from datetime import datetime,timezone
import gzip
from hashlib import sha256
from pathlib import Path
import subprocess
from math import isfinite


def summarize(rows,day):
    start=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())*1000000
    stop=start+900000000
    out=dict(date=day,buy_count=0,sell_count=0,buy_usdt=0.,sell_usdt=0.)
    for r in rows:
        t,seen=int(r['timestamp']),int(r['local_timestamp'])
        if not (start<=t<stop and start<=seen<stop):
            continue
        side=r['side']
        value=float(r['price'])*float(r['amount'])
        if (r['exchange']!='binance-futures' or r['symbol']!='BTCUSDT'
                or side not in ('buy','sell') or not (isfinite(value) and value>0)):
            raise ValueError(day)
        out[side+'_count']+=1
        out[side+'_usdt']+=value
    for side in ('buy','sell'):
        out[side+'_usdt']=round(out[side+'_usdt'],2) if out[side+'_count'] else None
    return out


if __name__=='__main__':
    pins=Path('liq_pins.txt').read_text().splitlines()
    out=[]
    with open('../btc81-90/events90.csv') as f:
        dates=[r['date'] for r in csv.DictReader(f) if r['date'].endswith('-01')]
    for d in dates:
        url='https://datasets.tardis.dev/v1/binance-futures/liquidations/'+d.replace('-','/')+'/BTCUSDT.csv.gz'
        p=Path('data/liq'+d[:4]+'.csv.gz')
        p.parent.mkdir(exist_ok=True)
        if not p.exists():
            subprocess.run(['curl','-fsSL','--max-time','45',url,'-o',str(p)],check=True)
        if sha256(p.read_bytes()).hexdigest()+'  '+str(p) not in pins:
            raise ValueError('archive revision')
        with gzip.open(p,'rt') as src:
            out.append(summarize(csv.DictReader(src),d))
    with open('snapshot_totals.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n')
        w.writeheader()
        w.writerows(out)

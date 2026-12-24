"""M14.28 #2420. Monday 00 UTC score, then compare known M14.17 weeks."""
import csv
import math
from datetime import datetime, timezone
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from fetch import COINS, MONTHS

BAR = 900000
DAY = BAR * 96
WEEK = DAY * 7
START = 1735689600000  # 2025-01-01 UTC
END = 1796083200000    # 2026-12-01 UTC exclusive
FIRST = START + 5 * DAY  # first complete Monday, 2025-01-06
MONDAYS = range(FIRST, END - WEEK + 1, WEEK)


def label(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%G-%V')


def closes(root,c):
    # Store only closes of the last Sunday and Saturday bars.
    need = {t-lag for t in MONDAYS for lag in (BAR,DAY+BAR)}
    values = {}
    expected = START
    for m in MONTHS:
        with zipfile.ZipFile(root/f'{c}USDT-15m-{m}.zip') as z:
            lines = z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
        for row in csv.reader(lines):
            if not row or not row[0].isdigit():
                continue
            t = int(row[0])
            if t!=expected or t>=END or int(row[6])!=t+BAR-1:
                raise ValueError('missing or out-of-period bar')
            if t in need:
                value = float(row[4])
                if not 0<value<math.inf:
                    raise ValueError('bad close')
                values[t]=value
            expected+=BAR
    if expected!=END or set(values)!=need:
        raise ValueError('incomplete coverage')
    return values


def score(bars,t):
    if t not in MONDAYS:
        raise ValueError('not a complete week')
    def ratio(c):
        return bars[c][t-BAR]/bars[c][t-BAR-DAY]
    btc=ratio('BTC')
    eth=ratio('ETH')/btc-1
    breadth=sum(ratio(c)>btc for c in COINS)
    return dict(week=label(t),eth_btc_pct=round(100*eth,6),outperform=breadth,
                alert=int(eth>0 and breadth>=8))


def evaluate(raw15,raw25,weeks):
    bars={c:closes(raw15,c) for c in COINS+['BTC']}
    bars['ETH']=closes(raw25,'ETH')
    scores=[score(bars,t) for t in MONDAYS]
    with weeks.open() as f:
        ref={r['week']:float(r['net']) for r in csv.DictReader(f)}
    if set(ref)!={label(t) for t in range(FIRST-WEEK,END,WEEK)}:
        raise ValueError('weekly reference')
    top=sorted(ref,key=ref.get,reverse=True)[:5]
    for row in scores:
        w=row['week']
        row.update(net=ref[w],top5=int(w in top),loss=int(ref[w]<0))
    return scores


if __name__=='__main__':
    data=evaluate(*map(Path,sys.argv[1:]))
    with open('weekly.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        out.writeheader()
        out.writerows(data)
    for a in (1,0):
        group=[r for r in data if r['alert']==a]
        print('alert',a,'weeks',len(group),'net',round(sum(r['net'] for r in group),2),
              'loss',sum(r['loss'] for r in group),'top5',[r['week'] for r in group if r['top5']])

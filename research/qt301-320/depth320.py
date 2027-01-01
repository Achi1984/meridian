"""Post hoc check of the only nonzero allocation. No routing."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'btc91-100'))
from oi100 import write
from fetch100 import source
from risk320 import read as table


def main():
    taken,=[r for r in table('decisions.csv') if r['reason']=='take']
    if taken['date']!='2026-06-06' or taken['side']!='-1':
        raise ValueError('review sample')
    event,=[r for r in table('../btc81-90/events90.csv') if r['date']==taken['date']]
    out=[]
    pins=set(Path('altpins.txt').read_text().splitlines())
    from fetch100 import fetch
    import csv,zipfile,io
    for d,sign in [('2026-06-06',-1),('2026-06-09',1)]:
        for s in event['top3'].split(','):
            u=source(d,'bookDepth').replace('BTCUSDT',s+'USDT')
            if fetch(u) not in pins:
                raise ValueError(u)
            with zipfile.ZipFile('data/'+u.split('/')[-1]) as z:
                with z.open(z.namelist()[0]) as f:
                    rows=[r for r in csv.DictReader(io.TextIOWrapper(f))
                          if d+' 00:19:00'<=r['timestamp']<d+' 00:20:00'
                          and float(r['percentage'])==sign]
            last=max(rows,key=lambda r:r['timestamp']) if rows else {}
            out.append(dict(day=d,symbol=s,side=sign,stamp=last.get('timestamp'),
                            depth_usdt=last.get('notional'),entry_notional=taken['per_coin_usdt']))
    write('altdepth.csv',out)


if __name__=='__main__':
    main()

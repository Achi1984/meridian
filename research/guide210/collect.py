"""One-off archive extraction. No accounts. Run with argument 0..5."""
import csv, json, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide-3586'))
sys.path.insert(0,str(ROOT/'guide20'))
from replay import load,replay
from markets import fetch,MARKETS
COINS='ETC XLM FIL UNI AAVE SUSHI COMP ZEC DASH XTZ'.split()


def panel(key):
    coin,year=key
    for attempt in range(2):
        try:
            if coin=='BTC':
                rows=[]
                for m in range(1,12 if year==2026 else 13):
                    data,h=fetch(f'monthly/klines/BTCUSDT/4h/BTCUSDT-4h-{year}-{m:02}')
                    rows.append((h,[(int(r[0])//1000,r[4]) for r in csv.reader(data) if r[0].isdigit()]))
                return coin,year,rows
            bars,rates,digest=load(coin+'USDT',year)
            trades=replay(bars,rates)
            for x in trades:
                i=(x['start']-bars[0][0])//14400
                s=x['side']
                level=(max if s==1 else min)(b[2 if s==1 else 3] for b in bars[i-56:i-1])
                x['distance']=s*(bars[i-1][4]-level)
                x['atr']=(x['risk']-.0016*x['entry'])/2
            return coin,year,digest,[b[4] for b in bars],trades
        except Exception as e:
            if attempt:
                return coin,year,'ERROR',str(e)[:100]
            time.sleep(2)


def more(key):
    day,s=key
    name=s+'USDT'
    try:
        data,h=fetch(f'daily/klines/{name}/5m/{name}-5m-{day}')
        return day,s,h,[(int(r[0])//1000,float(r[1])) for r in csv.reader(data)
                         if r[0].isdigit() and int(r[0])//60000%120==115]
    except Exception as e:
        return day,s,'ERROR',str(e)[:100]


if __name__=='__main__':
    i=int(sys.argv[1])
    keys=[(s,y) for s in COINS+['BTC'] for y in range(2022,2027)]
    if i==5:
        keys=[(day,s) for day in Path(__file__).with_name('days.txt').read_text().split() for s in MARKETS[1:]]
    else:
        keys=keys[i::5]
    with ThreadPoolExecutor(4) as p:
        for record in p.map(more if i==5 else panel,keys):
            print(json.dumps(record,separators=(',',':')),flush=True)

"""Frozen historical USDT-swap inventory. First coverage is not a listing."""
import csv,hashlib
from pathlib import Path
from datetime import date,timedelta
from independent.reference import entry
ROOT=Path(__file__).resolve().parents[1]
DAY=timedelta(days=1)
START=date(2021,12,1)
END=date(2026,12,1)
EXCLUDED = set(('BTC ETH BTCDOM DEFI BLUEBIRD FOOTBALL UST USTC USDC TUSD USDE USDP '
                'FDUSD USDS USD1 BUSD DAI FRAX USDD PYUSD RLUSD XAU XAG XPT XPD PAXG XAUT '
                'GOLD SILVER CL BZ WTI BRENT COPPER NATGAS USOIL UKOIL SPX500 NAS100 SPY QQQ '
                'AAPL TSLA GOOGL GOOG MSFT NVDA META PLTR AMZN AMD MSTR COIN INTC HOOD '
                'AVGO ORCL CRCL MU NFLX TSM BABA XOM HYPEINDEX EUR GBP JPY AUD').split())
EXCLUDED.update((ROOT/'registry/noncrypto.txt').read_text().split())


def btc():
    px={}
    for line in (ROOT/'risk/files.sha256').read_text().splitlines()[:8]:
        digest,name=line.split()
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest: raise ValueError(name)
        with (ROOT/name).open() as f:
            for c,d,x,_,v in csv.reader(f):
                if c=='BTCUSDT' and d<str(END) and float(v)>0: px[date.fromisoformat(d)]=float(x)
    return px


def universe():
    px=btc()
    with (ROOT/'events2329.csv').open() as f:
        other={r['coin']:r['day'] for r in csv.DictReader(f) if r['age']=='7'}
    out=[]
    with open('meta.csv') as f:
        for r in csv.DictReader(f):
            inst=r['inst']
            symbol=inst.removesuffix('-USDT-SWAP')
            d=date.fromisoformat(entry(r['start']))
            if not symbol.isalnum() or not inst.endswith('-USDT-SWAP'): raise ValueError(inst)
            day=d-7*DAY
            ref=other.get(symbol+'USDT','')
            move=None
            if not START<=d or d+5*DAY>=END: status='outside'
            elif symbol in EXCLUDED: status='excluded'
            elif not ref: status='unmatched'
            else:
                move=100*(px[d-DAY]/px[d-31*DAY]-1)
                status='flat' if abs(move)<=5 else 'directional'
            out.append(dict(inst=inst,coverage_day=day,day=d,btc=move,binance_day=ref,status=status))
    return sorted(out,key=lambda r:r['inst'])


if __name__=='__main__':
    rows=universe()
    with open('candidates.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

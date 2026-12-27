"""M20.91–93. Completed spot days only. Never infer unavailable inputs."""
import csv,math,sys,hashlib,io,zipfile
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
from statistics import median,mean
import corr
from engine import save,day
from trades81 import rounded

D=corr.DAY
PEERS=('ADA','DOGE','ETH','SOL','XRP')

def allow(peers,asset,btc):
    if not isinstance(peers,list) or len(peers)!=5 or not all(type(v) in (float,int) and math.isfinite(v) for v in [*peers,asset,btc]):
        return False
    return sum(v>0 for v in peers)>=3 and asset>btc


def spot(root):
    prices,volumes={},{}
    for symbol in (*PEERS,'ALGO','BTC'):
        prices[symbol]=p={}
        volumes[symbol]=v={}
        for y in range(2021,2027):
            for m in range(1,13):
                month=f'{y}-{m:02}'
                if not '2021-11'<=month<='2026-11':
                    continue
                path=corr._source(root,symbol,month)
                if symbol=='BTC' and y>=2024:
                    path=root/'m193/cache'/path.name
                if not path.exists():
                    continue
                data=path.read_bytes()
                if hashlib.sha256(data).hexdigest()!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
                    raise ValueError('checksum')
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    name,=archive.namelist()
                    daily=defaultdict(dict)
                    for line in archive.read(name).splitlines():
                        fields=line.split(b',')
                        raw=int(fields[0])
                        k=1000 if raw>=10**15 else 1
                        t=raw//k
                        d,i=divmod(t,D)
                        if t>=corr.END or raw%(k*corr.BAR) or i in daily[d]:
                            raise ValueError('invalid bar')
                        if int(fields[6])+1!=raw+k*corr.BAR:
                            continue
                        close,vol=float(fields[4]),float(fields[5])
                        if not (0<close<math.inf and 0<=vol<math.inf):
                            raise ValueError('invalid quote')
                        daily[d][i]=vol
                        if i==D-corr.BAR and vol>0:
                            p[d]=close
                    for d,bars in daily.items():
                        if len(bars)==96:
                            v[d]=math.fsum(bars.values())
    return prices,volumes


def features(symbol,entry,prices,volumes):
    if not corr.START<=entry<corr.END:
        raise ValueError('locked')
    d=entry//D-1
    def ret(s):
        p=prices[s]
        return p[d]/p[d-7]-1 if d in p and d-7 in p else None
    peers=[ret(s) for s in PEERS]
    asset,btc=ret(symbol),ret('BTC')
    vol=volumes[symbol]
    mult=None
    if all(i in vol for i in range(d-20,d+1)):
        med=median(vol[i] for i in range(d-20,d))
        if med>0:
            mult=vol[d]/med
    return dict(positive=sum(v>0 for v in peers) if None not in peers else None,
                asset=asset,btc=btc,excess=asset-btc if None not in (asset,btc) else None,
                vol_ratio=mult,passed=allow(peers,asset,btc),**dict(zip(PEERS,peers)))


def analyze(data,source,out):
    groups=defaultdict(list)
    panel=spot(data)
    detail=[]
    with open(source) as f:
        for x in csv.DictReader(f):
            t=int(x['entry'])
            obs=features(x['symbol'],t,*panel)
            row={**x,**obs}
            detail.append(row)
            groups[x['era'],x['bp'],x['leg'],x['outcome']].append(row)
    summary=[]
    for (era,bp,leg,outcome),g in sorted(groups.items()):
        r=dict(era=era,bp=bp,leg=leg,outcome=outcome,n=len(g))
        for field in ('positive','excess','vol_ratio'):
            values=[x[field] for x in g if x[field] is not None]
            r[field+'_n']=len(values)
            r[field+'_mean']=mean(values) if values else None
            r[field+'_median']=median(values) if values else None
        r['qualified']=sum(x['passed'] for x in g) if leg=='long' else None
        summary.append(r)
    save(out/'features.csv',detail)
    save(out/'conditions.csv',rounded(summary))

if __name__=='__main__':
    analyze(*map(Path,sys.argv[1:]))

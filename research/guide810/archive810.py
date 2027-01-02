"""Public archives only. Capture only quotes and the additional mix ledger."""
from pathlib import Path
import sys,csv,json,urllib.request,urllib.parse,gzip,io
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/('guide'+x)) for x in ('760','610','20')]
from fetch760 import files,ts

def quotes(y):
    with open(root/'guide760/okx.csv') as f:
        r=next(r for r in csv.DictReader(f) if r['coin']=='WLD' and int(r['year'])==y and r['side']=='-1')
    start,end=int(r['start']),int(r['end'])
    out={}
    for day in sorted({x//86400*86400 for x in (start,end)}):
        todo=[x*1000+d for x in (start,end) if day<=x<day+86400 for d in (0,250,1000)]
        options=files('WLD',6,day,day+86400)
        if not options:
            continue
        u=urllib.parse.urlparse(options[0]['url'])
        assert u.hostname in ('qp-pri-hk.oss-cn-hongkong.aliyuncs.com','static.okx.com')
        req=urllib.request.Request(u._replace(scheme='https').geturl(),headers={'User-Agent':'Meridian-paper/1'})
        with urllib.request.urlopen(req,timeout=90) as raw,gzip.GzipFile(fileobj=raw) as gz:
            lines=io.TextIOWrapper(gz,encoding='utf-8-sig')
            header=next(csv.reader([next(lines)]))
            base=int('bidPx0' not in header)
            keys=['timeMs','exchTimeMs']+[s+str(level) for level in range(base,base+5) for s in ('bidPx','bidSz','bidCnt','askPx','askSz','askCnt')]
            if 'bid_1_px' in header:
                keys=header[:2]+[f'{s}_{i}_{field}' for i in range(1,6) for s in ('bid','ask') for field in ('px','qty','ordCnt')]
            if not set(keys)<=set(header):
                raise ValueError('unsupported depth schema')
            indices=list(map(header.index,keys))
            for line in lines:
                row=line.rstrip().split(',')
                a,b=(row[i] for i in indices[:2])
                if min(int(a),int(b))<todo[0]:
                    continue
                while todo and min(int(a),int(b))>=todo[0]:
                    t=todo.pop(0)
                    if max(int(a),int(b))-t<=5000:
                        out[t]=[row[i] for i in indices]
                if not todo:
                    break
    return out

def december():
    from markets import fetch
    from prepare610 import tape,run
    a,b=ts(2026,12),ts(2027)
    out,pins=[],{}
    def rows(c,k,m):
        if m==12:
            from concurrent.futures import ThreadPoolExecutor
            def daily(day):
                p=f'daily/klines/{c}/{k}/{c}-{k}-2026-12-{day:02}'
                lines,pins[p]=fetch(p)
                return [r for r in csv.reader(lines) if r[0].isdigit()]
            with ThreadPoolExecutor(4) as pool:
                return [r for d in pool.map(daily,range(1,32)) for r in d]
        folder='fundingRate/'+c if k=='fundingRate' else 'klines/'+c+'/'+k
        p=f'monthly/{folder}/{c}-{k}-2026-{m}'
        lines,pins[p]=fetch(p)
        return [r for r in csv.reader(lines) if r[0].isdigit()]
    btc={int(r[0])//1000:float(r[4]) for m in (11,12) for r in rows('BTCUSDT','4h',m)}
    for c in ('SOL','WLD'):
        s=c+'USDT'
        bars={int(r[0])//1000:[int(r[0])//1000,*map(float,r[1:5])] for m in (11,12) for r in rows(s,'30m',m)}
        mins={int(r[0])//1000:tuple(map(float,[*r[1:4],r[5]])) for r in rows(s,'1m',12) if int(r[0])%1800000==0}
        rates={}
        assert sorted(mins)==list(range(a,b,1800))
        for r in run(a,b,bars,rates,tape(a,b,bars,mins,btc),'mix'):
            out.append(dict(zip('coin start end side entry exit funding size neutral rising kind'.split(),[c,*r])))
    return dict(rows=out,pins=pins,funding_available=False)

if __name__=='__main__':
    i=int(sys.argv[1])
    print(json.dumps(december() if i==3 else quotes(2023+i)))

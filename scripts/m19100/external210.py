"""RE21–25. Long/cash and two-legged dollar-neutral-at-entry adaptations."""
from concurrent.futures import ThreadPoolExecutor
import csv
import math
from pathlib import Path
from statistics import mean,pstdev
import subprocess
import sys

import panel205
import historical185 as earlier
import bridge190 as later
from history import guard
from short125 import DAY,STEP

EARLY=earlier.START
START=EARLY-31*DAY
END=later.END
MONTHS=('2021-12',)+earlier.MONTHS+later.MONTHS
SYMBOLS=('BTC','ETH')
ERAS=[('2022-23',EARLY+28*DAY,later.START),
      ('2024-26',later.START+28*DAY,END)]


def source(root,symbol,month,funding):
    guard(END)
    if symbol not in SYMBOLS or month not in MONTHS:
        raise ValueError('scope')
    pair=symbol+'USDT'
    kind='fundingRate' if funding else '15m'
    name=f'{pair}-{kind}-{month}.zip'
    for folder in ('m19185','m19190','m19170','m195relative/cache','m193/cache'):
        path=root/folder/(name if funding else 'perp-'+name)
        if path.is_file() and path.with_suffix('.zip.CHECKSUM').is_file():
            return path,None
    directory=f'fundingRate/{pair}' if funding else f'klines/{pair}/15m'
    return root/'m19210'/name,earlier.BASE+directory+'/'+name


def acquire(root=Path('/tmp')):
    guard(END)
    root=Path(root)
    (root/'m19210').mkdir(parents=True,exist_ok=True)
    jobs=[]
    paths=[]
    for symbol in SYMBOLS:
        for month in MONTHS:
            for funding in (False,True):
                if funding and month=='2021-12':
                    continue
                path,url=source(root,symbol,month,funding)
                paths.append(path)
                if url:
                    for ext in ('','.CHECKSUM'):
                        f=path.with_name(path.name+ext)
                        if not f.exists():
                            jobs.append((f,url+ext))
    def fetch(args):
        guard(END)
        path,url=args
        r=subprocess.run(['curl','-fsSL','--max-time','20','--retry','2',url],capture_output=True)
        if r.returncode:
            print('missing',path.name,r.stderr[:90],flush=True)
        else:
            path.write_bytes(r.stdout)
    print('requests',len(jobs),flush=True)
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,jobs))
    for path in paths:
        earlier.checked(path)
    print('verified',len(paths))


def perp(root,s):
    opens,closes={},{}
    for month in MONTHS:
        for r in earlier.rows(source(root,s,month,False)[0]):
            t=int(r[0])
            if not START<=t<END or t%STEP or t in opens or int(r[6])>=t+STEP:
                raise ValueError((s,t))
            opens[t]=float(r[1])
            if (t+STEP)%DAY==0:
                closes[t+STEP]=float(r[4])
    rates=earlier.settlements(((int(r[0]),int(r[1]),float(r[2])) for month in MONTHS[1:]
                              for r in earlier.rows(source(root,s,month,True)[0])),stop=END,s=s)
    print(s,len(opens),len(closes),len(rates),flush=True)
    return closes,opens,rates


def zscore(closes,t):
    pair=len(closes)==2
    window=30 if pair else 20
    def value(day):
        return math.log(closes[0][day]/closes[1][day]) if pair else closes[0][day]
    sample=[value(t-(i+int(pair))*DAY) for i in range(window)]
    sd=pstdev(sample)
    return (value(t)-mean(sample))/sd if sd else 0.


def replay(markets,start,stop,bp):
    guard(stop)
    if start<EARLY or start>=stop or stop>END or start%DAY or stop%DAY:
        raise ValueError('scope')
    closes=[m[0] for m in markets]
    pair=len(markets)==2
    fee=bp/10000
    equity=1000.
    out=[]
    side=0
    for t in range(start,stop,DAY):
        z=zscore(closes,t)
        if not side:
            side=1 if z< -2 else (-1 if pair and z>2 else 0)
            if not side:
                continue
            entry=t+STEP
            budget=min(equity,1000)/(1+fee)/len(markets)
        if side*z>=0 or t+STEP-entry>=10*DAY:
            exit_ts=t+STEP
        elif t==stop-DAY:
            exit_ts=stop-STEP
        else:
            continue
        gross=cost=funding=0.
        for j,(_,opens,rates) in enumerate(markets):
            a,b=opens[entry],opens[exit_ts]
            qty=budget/a
            sign=side*(-1)**j
            gross+=qty*sign*(b-a)
            cost+=qty*(a+b)*fee
            funding-=qty*sign*math.fsum(opens[k]*rates[k] for k in range(entry+STEP,exit_ts+1,STEP) if k in rates)
        net=gross-cost+funding
        equity+=net
        if equity<=0:
            raise ValueError('insolvent')
        out.append((entry,exit_ts,net,gross,cost,funding,side))
        side=0
    return out


def main(root):
    from weeks import summarize
    pair=[perp(root,s) for s in SYMBOLS]
    portfolios={'BTC_ETH_perp':pair}
    for s in SYMBOLS:
        bars,opens=panel205.build(root,s)
        portfolios[s+'_spot']=[({t+panel205.BLOCK:b[3] for t,b in bars.items() if (t+panel205.BLOCK)%DAY==0},opens,{})]
    rows=[]
    for name,markets in portfolios.items():
        for era,start,stop in ERAS:
            for bp in (7,14):
                trades=replay(markets,start,stop,bp)
                report=summarize([(r[1],r[2]) for r in trades],set())
                rows.append(dict(name=name,era=era,bp=bp,n=len(trades),exit_weeks=report['weeks'],
                                 gross=sum(r[3] for r in trades),fees=sum(r[4] for r in trades),
                                 funding=sum(r[5] for r in trades),net=report['total'],ex5=report['own'],
                                 realized_dd_pct=report['dd_pct'],forced=sum(r[1]==stop-STEP for r in trades)))
    with open('external210.csv','w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else '/tmp'))

"""Audit only. Opening print is never treated as a locally received quote."""
from pathlib import Path
from decimal import Decimal as D
import sys,json,zipfile
from datetime import datetime,timezone
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end40'))
from timing40 import checkfiles,T
from verify35 import read,check

def load(file,pin):
    return json.loads(read(ROOT/file,pin),parse_float=D)

def firsts(symbol,starts):
    days=defaultdict(set)
    bar=900000 if symbol=='ALGO' else 1800000
    for start in starts:
        check(start%bar==0 and 1796083200000<=start<1798416000000)
        day=datetime.fromtimestamp(start/1000,timezone.utc)
        day=datetime.fromtimestamp(day.timestamp()+28800,timezone.utc).date()
        days[day].add(start)
    out={}
    for day,targets in days.items():
        name=symbol+'-USDT-SWAP'
        p=T/f'{name}-trades-{day}.zip'
        with zipfile.ZipFile(p) as z,z.open(p.stem+'.csv') as stream:
            next(stream)
            for raw in stream:
                inst,ident,side,px,qty,t,_=raw.split(b',')
                ts=int(t)
                start=ts-ts%bar
                if start not in targets:continue
                check(inst.decode()==name)
                cand=ts,int(ident),D(px.decode())
                if start not in out or cand<out[start]:out[start]=cand
    check(set(out)==set(starts))
    return out

def audit(budget,unit,model,lots,value,fee):
    check(min(budget,unit,model,lots,value)>0 and fee>=0)
    check(int(budget/(model*unit))==lots)
    return dict(lots=lots,notional=value,above=value>budget,with_fee_above=value+fee>budget,
                excess=max(D(0),value-budget),actual=None)

def run():
    checkfiles()
    events=load('events40.json','422b338045345de9056de8302ecfb3211634f6321313b851a749eba6ec273640')
    data=load('diagnostics35.json','a4bdd7e4f1444949c32dc2593f087034ecc560743d6de752bf12471adfae87b9')
    replay=load('replay50.json','766f26a9f2a099c286760cd777e253b0c65a94de206f8d953bb2645cdfbfa93c')
    w=load('input/wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    result={}
    for sym,budget,unit in [('ALGO',1000,10),('WLD',100,1)]:
        algo=sym=='ALGO'
        src=[r for r in events['algo'] if r['leg']=='entry'] if algo else w['accounts']['baseline']['ledger']
        starts=[r['at' if algo else 'entry_ms'] for r in src]
        prints=firsts(sym,starts)
        rows=[]
        for n,(r,start) in enumerate(zip(src,starts),1):
            leg,=[l for l in data['legs'] if l['symbol']==sym and l['leg']=='entry' and l['n']==n]
            ts,ident,px=prints[start]
            model=D(leg['model'])
            check(abs(px*(1 if algo else 1+r['side']*D('0.0005'))-model)<D('1e-12'))
            row=audit(budget,unit,model,leg['lots'],D(leg['value']),D(leg['fee']))
            observed=r['cmd' if algo else 'signal_observed_ms']
            row.update(n=n,opening=start,first_ts=ts,trade_id=ident,px=px,model=model,
                       logged=observed,first_before_logged=ts<observed,local_receipt=None)
            if algo:
                row['early']={}
                for d,sc in replay[sym].items():
                    b=sc['rows'][n-1]['books'][0]
                    check(b['ts']>start+int(d))
                    row['early'][d]=dict(before_print=start+int(d)<=ts,book_before_print=b['ts']<=ts,
                          above=D(b['value'])>budget,with_fee_above=D(b['value'])+D(b['fee'])>budget)
            rows.append(row)
        result[sym]=dict(rows=rows,above=sum(r['above'] for r in rows),
                         with_fee_above=sum(r['with_fee_above'] for r in rows))
    return result
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))

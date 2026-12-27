"""Offline-only. Fixed decision rule #2945, no fitting."""
import csv,math,sys
from collections import defaultdict
from datetime import date,timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import engine, risk51
from engine import A,B,day,save
from gate96 import metrics
from features91 import spot, features
from trades81 import rounded

BTC='6c202c40ac1b9ffe53fed2bcd7495941508801cccf4697f5d6d51f4a79abf6eb'
MODES=('fixed','exit','gate_limit','defensive','defensive_exit')


def exit_index(values):
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError('bad marks')
    armed=False
    for i,x in enumerate(values):
        if armed and x<=.005:
            return min(i+1,len(values)-1)
        if x>=.01:
            armed=True
    return len(values)-1


def weight(window):
    if len(window)!=200 or not all(type(v) in (float,int) and math.isfinite(v) and v>0 for v in window):
        raise ValueError('BTC coverage')
    return .5 if window[-1]<math.fsum(window)/200 else 1.


def btc_window(prices,t):
    d=day(t)
    if d>date(2026,11,30):
        raise ValueError('locked')
    return [prices[d-timedelta(days=i)] for i in range(200,0,-1)]


def load_btc(path):
    if sha256(path.read_bytes()).hexdigest()!=BTC:
        raise ValueError('BTC snapshot')
    with path.open() as f:
        return {date.fromisoformat(d):float(p) for d,p in csv.reader(f)}


def path_returns(root,era,bp,row):
    start,end,net7,net14,symbol=row
    prices,rates=risk51.path(root,era,symbol,start,end)
    marks=list(risk51.mark(prices,rates,start,end,1.,bp,set()))
    if abs(marks[-1][1]-(net7 if bp==7 else net14))>1e-8:
        raise ValueError('exit price mismatch')
    return [(t,x) for t,x,_,_ in marks]


def book(case,mode,weights,allowed,earlier):
    era,bp,algo,long,changes=case
    if mode not in MODES or bp not in (7,14):
        raise ValueError('invalid case')
    limit=mode not in ('fixed','exit')
    fee=bp/10000
    cash={A:500.,B:500.}
    held={}
    opens=defaultdict(list)
    closes=defaultdict(list)
    result=[]
    for leg,stream in [('algo',algo),('long',long)]:
        for t,end,p7,p14,value in stream:
            if not engine.PERIODS[era][0]<=day(t)<=day(end)<=engine.PERIODS[era][1] or t>=end:
                raise ValueError('calendar')
            ret=p7 if bp==7 else p14
            if leg=='long':
                if limit and not allowed[t,value]:
                    continue
                if mode in ('exit','defensive_exit'):
                    end,ret=earlier[t,value]
            opens[t].append((leg,value,end,ret))
            opens[end]
            if leg=='algo' and str(t) in changes:
                opens[changes[str(t)][0]]
    for t in sorted(opens):
        for key,entry,symbol,size,ret,final in sorted(closes[t]):
            book_id,leg=key
            pnl=size*ret
            cash[book_id]+=pnl
            if final:
                del held[key]
            else:
                held[key]-=size*(1+fee)
            result.append(dict(era=era,bp=bp,base=book_id,entry=entry,exit=t,
                               sleeve=leg,symbol=symbol,size=size,pnl=pnl))
        for leg,value,end,ret in sorted(opens[t]):
            is_algo=leg=='algo'
            symbol='ALGO' if is_algo else value
            w=weights[t] if mode.startswith('defensive') else 1.
            requests={}
            for account in ((A,B) if is_algo else (B,)):
                if (account,leg) in held:
                    raise ValueError('same-leg overlap')
                cap=min(cash[account],500.)
                if cap<=0:
                    raise ValueError('insolvent')
                used=math.fsum(n for (k,_),n in held.items() if k==account)
                budget=max(0.,min(cap*w*(1 if account==A else .5),cap-used))/(1+fee)
                requests[account]=math.floor(budget/value/10) if is_algo else budget
            if is_algo and limit:
                lots=int(Decimal(500)//(Decimal(str(value))*10))
                requests[A],requests[B]=engine.allocate(requests[A],requests[B],lots)
            for account,n in requests.items():
                size=n*10*value if is_algo else n
                if size<=1e-9:
                    continue
                key=account,leg
                held[key]=size*(1+fee)
                if math.fsum(x for (k,_),x in held.items() if k==account)>min(cash[account],500.)+1e-7:
                    raise ValueError('capital exceeded')
                if is_algo and str(t) in changes:
                    early,part,frac=changes[str(t)]
                    if not t<early<end or frac not in (.5,1.):
                        raise ValueError('split')
                    sold=n//2*10*value if frac==.5 else size
                    if sold:
                        closes[early].append((key,t,symbol,sold,part,sold==size))
                        size-=sold
                if size:
                    closes[end].append((key,t,symbol,size,ret,True))
    if held or abs(sum(cash.values())-1000-math.fsum(r['pnl'] for r in result))>1e-7:
        raise ValueError('settlement')
    return result


def run(root,terms,btc,out):
    panel=spot(root)
    prices=load_btc(btc)
    scores,detail=[],[]
    for case in engine.inputs(terms):
        era,bp,algo,long,_=case
        fixed=engine.simulate(*case,'fixed')[0]
        live={(r['sleeve'],r['entry']) for r in fixed}
        # Only signals that originally traded can enter. Early exits create no new candidates.
        case=era,bp,[r for r in algo if ('algo',r[0]) in live],[r for r in long if ('long',r[0]) in live],case[-1]
        weights={r[0]:weight(btc_window(prices,r[0])) for r in case[2]+case[3]}
        earlier,allowed={},{}
        for r in case[3]:
            t,end,_,_,sym=r
            marks=path_returns(root,era,bp,r)
            idx=exit_index([x for _,x in marks])
            earlier[t,sym]=marks[idx]
            allowed[t,sym]=features(sym,t,*panel)['passed']
            detail.append(dict(era=era,bp=bp,symbol=sym,entry=t,old_end=end,new_end=marks[idx][0],
                               old_ret=marks[-1][1],new_ret=marks[idx][1],weight=weights[t],gate=allowed[t,sym]))
        base={}
        for mode in MODES:
            rows=book(case,mode,weights,allowed,earlier)
            if mode=='fixed' and rows!=fixed:
                raise ValueError('baseline mismatch')
            save(out/f'{mode}_{era}_{bp}.csv',rows)
            for scope in ('rotation','pair'):
                score=metrics(root,era,bp,mode,scope,rows)
                if mode=='fixed':
                    base[scope]=score['net']
                delta=score['net']-base[scope]
                scores.append(dict(**score,delta=delta,pass_case=delta>0 and score['net']>0 and
                                  score['dd15_pct']<15 and score['without5weeks']>0))
    save(out/'scenarios.csv',rounded(scores))
    save(out/'decisions.csv',detail)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))

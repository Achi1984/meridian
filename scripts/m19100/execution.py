"""Read-only, same-signal M19.78 benchmark. No order calls or account access."""
from concurrent.futures import ThreadPoolExecutor
import math
import feeds
from capture import M,Q,NAMES,LOCK,guard,clock

FEE=.0007
DAY8=480*M
feeds.URL['minutes']=feeds.OKX+'market/candles?instId='+feeds.ID+'&bar=1m&limit=45'

def depth(b):
    def sweep(side):
        levels=b[side]
        q=math.floor(1000/(1+FEE)/b['ask']/10)*10
        left=q
        amount=0
        for price,size in levels:
            take=min(left,size)
            left-=take
            amount+=take*price
            if left<=0:break
        return dict(levels=len(levels),target_qty=q,capacity_usdt=sum(p*v for p,v in levels),
                    filled=left==0 and q>0,vwap=amount/q if left==0 and q else None)
    return dict(timestamp=b['quote_ms'],spread_bp=b['spread_bps'],bid=b['bid'],ask=b['ask'],
                buy=sweep('asks'),sell=sweep('bids'))

def minutes(rows,t,now):
    bars={}
    for r in rows:
        at=feeds.stamp(r[0])
        if not t-31*M<=at<=t+6*M or r[8]!='1' or at+M>now:continue
        if at%M or at in bars:raise ValueError('grid')
        bars[at]=(feeds.positive(r[1]),feeds.positive(r[4]),feeds.positive(r[5],True))
    return dict(close=bars[t-M][1],previous=bars[t-31*M][1],
                opens=[bars[t+i*M][0] if bars[t+i*M][2]>0 else None for i in range(7)])

def collect(t):
    guard(clock()+90000)
    out={}
    keys=['meta','book','minutes','oi']+(['funding'] if not t%DAY8 else [])
    with ThreadPoolExecutor(5) as pool:
        jobs={key:pool.submit(feeds.request,key) for key in keys}
        get=lambda k: jobs[k].result()
        def optional(label,fn):
            try:out[label]=fn()
            except Exception as e:out.setdefault('errors',{})[label]=type(e).__name__
        optional('depth',lambda:depth(feeds.book(get('meta'),get('book'),clock())))
        optional('bars',lambda:minutes(get('minutes'),t,clock()))
        optional('oi',lambda:feeds.interest(get('oi'),t,clock())[t-5*M])
        if 'funding' in jobs:
            optional('rate',lambda:feeds.funding(get('funding'),clock())[t])
    return out

def plan(n,t,series,last):
    if t+240*M>last:return None
    entry=series[t]['bars']['opens'][5]
    if not entry:raise ValueError('no entry trade')
    end=240
    if n!='Control':
        d=series[t+240*M]
        b=d['bars']
        if b['close']>max(entry,b['previous']) and d['oi']>series[t]['oi']:
            end=480
            if n=='Adaptive':
                for k in (300,360,420):
                    if t+k*M>last:return None
                    b=series[t+k*M]['bars']
                    if b['close']<entry or b['close']<=b['previous']:
                        end=k
                        break
    if t+end*M>last:return None
    prices=series[t+end*M]['bars']['opens']
    lag=next((i for i,v in enumerate(prices) if v),None)
    if lag is None:raise ValueError('unpriced exit')
    exit_at=t+(end+lag)*M
    carry=0.
    for at in range(((t+5*M)//DAY8+1)*DAY8,exit_at+1,DAY8):
        carry-=series[at]['rate']*series[at]['bars']['opens'][0]
    return entry,prices[lag],carry,exit_at

def compare(state,series,now):
    guard(now)
    if state['last']>now:raise ValueError('future state')
    times=[s['t'] for s in state['signals']]
    if times!=sorted(set(times)) or any(t%Q or t>now for t in times):raise ValueError('signals')
    results={}
    for n in NAMES:
        a=state['accounts'][n]
        trades={p['signal']:p for p in a['trades']}
        if len(trades)!=len(a['trades']) or not set(trades)<=set(times):raise ValueError('paper keys')
        cash=1000.
        free=0
        rows=[]
        for s in state['signals']:
            t=s['t']
            p=trades.get(t)
            row=dict(signal=t,paper=s[n],paper_net=p['net'] if p else None)
            rows.append(row)
            if t+5*M<free:
                row['status']='reference_occupied'
                continue
            try:
                trade=plan(n,t,series,now//Q*Q)
            except (KeyError,ValueError,TypeError):
                row['status']='missing_reference'
                # The subsequent account size and availability are then unknown.
                break
            if trade is None:
                row['status']='pending_reference'
                free=now+1
                continue
            x,y,carry,free=trade
            if free>now:raise ValueError('lookahead')
            q=min(cash,1000.)/x
            per_unit=y-x-FEE*(x+y)+carry
            cash+=q*per_unit
            row.update(reference_net=q*per_unit,reference_exit=free,entry=x,exit=y)
            if not p:
                row['status']='pending_paper' if s[n]=='filled' else 'not_filled'
                continue
            z=p['qty']
            parts=dict(size=(z-q)*per_unit,entry_price=z*(x-p['ask']),exit_price=z*(p['bid']-y),
                       fees=z*FEE*(x+y)-p['fees'],funding=p['funding']-z*carry)
            delta=p['net']-q*per_unit
            if not math.isclose(sum(parts.values()),delta,abs_tol=1e-7,rel_tol=0):raise ValueError('attribution')
            row.update(status='paired',delta_usdt=delta,parts=parts,entry_ms=p['entry']-t-5*M,
                       exit_ms=p['exit']-free,same_horizon=(p['due']==(free-t)//Q*15))
        paired=[x for x in rows if x['status']=='paired']
        results[n]=dict(rows=rows,unresolved=len(times)-len(rows),pairs=len(paired),
                        delta_usdt=sum(x['delta_usdt'] for x in paired) if paired else None)
    return results

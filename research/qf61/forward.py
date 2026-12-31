"""QF67–69: paired, explicitly labelled shadow equity paths, UTC only."""
import math
from compare import CAP
from evidence import FIRST, WEEK

MINUTE = 60000
ARMS = ('ALGO-120','ALGO-240','WLD')


def number(v):
    return type(v) in (float,int) and math.isfinite(v)


def portfolio(arms,grouped):
    if set(arms)!=set(ARMS):
        raise ValueError('incomplete arms')
    gross = 0.
    by = {'ALGO':0.,'WLD':0.}
    lots = set()
    for arm in ARMS:
        item=arms[arm]
        n,p,lot=item['nominal'],item['mark_pnl'],item['lot']
        if not number(n) or not number(p) or n<0:
            raise ValueError('invalid position')
        if not n:
            if p or lot is not None:
                raise ValueError('invalid flat arm')
            continue
        if not isinstance(lot,str) or not lot.strip():
            raise ValueError('missing identifier')
        gross += n
        asset=arm.split('-')[0]
        if asset=='ALGO':
            lots.add(lot)
        by[asset]+=p
    if grouped and len(lots)>1:
        raise ValueError('duplicate ALGO exposure')
    if gross>CAP+1e-8:
        raise ValueError('over cap')
    pnl = math.fsum(by.values())
    return dict(gross=gross,pnl=pnl,breach=min(pnl,*by.values())<=-10,
                remaining=max(0.,10-gross*.055))


def paired_week(start,now,rows):
    """One joint row/minute. Account balances exclude open PnL. No cash flows."""
    if type(start)!=int or start<FIRST or (start-FIRST)%WEEK or now<start+WEEK:
        raise ValueError('not a complete eligible week')
    paths={'U':[],'G':[]}
    locks={}
    initial_locks={}
    n=0
    for row in rows:
        t=start+n*MINUTE
        if (n>=10080 or row['ms']!=t or row['rules']!='QF61-v1' or
                row['quality'] is not True or not row['source'] or
                not t<=row['exchange_ms']<=row['received_ms']<t+MINUTE):
            raise ValueError('gap or timestamp mismatch')
        for k in paths:
            sample=row[k]
            if (sample['rule_id']!='QF61-v1-'+k or sample['ms']!=t or sample['source']!=row['source'] or
                    sample['cash_flow']!=0 or not number(sample['balance']) or
                    not number(sample['opening_equity']) or type(sample['prior_lock'])!=bool):
                raise ValueError('incomparable accounts')
            if not n:
                if start==FIRST and (sample['opening_equity']!=1000 or sample['prior_lock']):
                    raise ValueError('invalid initial state')
                paths[k].append(sample['opening_equity'])
                locks[k]=sample['prior_lock']
                initial_locks[k]=locks[k]
            if sample['opening_equity']!=paths[k][0] or sample['prior_lock']!=locks[k]:
                raise ValueError('state discontinuity')
            q=portfolio(sample['arms'],k=='G')
            if type(sample['new_entry'])!=bool or (locks[k] and sample['new_entry']):
                raise ValueError('invalid admission')
            locks[k] = (locks[k] or q['breach']) and q['gross']>0
            paths[k].append(sample['balance']+q['pnl'])
        n+=1
    if n!=10080:
        raise ValueError('incomplete week')
    result={}
    for k,path in paths.items():
        high=path[0]
        dd=0.
        for value in path:
            high=max(high,value)
            dd=max(dd,high-value)
        result[k]=dict(start_lock=initial_locks[k],net=path[-1]-path[0],dd=dd,end_lock=locks[k],
                       opening=path[0],closing=path[-1])
    result['delta']=result['G']['net']-result['U']['net']
    return result


def registry(now,series):
    """Include every elapsed week, including missing and invalid periods."""
    out=[]
    prev=None
    for t in range(FIRST,now-WEEK+1,WEEK):
        try:
            values=paired_week(t,now,series[t])
            if prev:
                for k in ('U','G'):
                    if (values[k]['opening']!=prev[k]['closing'] or
                            values[k]['start_lock']!=prev[k]['end_lock']):
                        raise ValueError('balance discontinuity')
            out.append(dict(start=t,status='shadow',values=values))
            prev=values
        except (KeyError,ValueError,TypeError,OverflowError) as err:
            out.append(dict(start=t,status='unverified',reason=str(err)))
            prev=None
    return out

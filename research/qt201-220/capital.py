"""QT211–215. Independent accounting from pinned QT200 records, offline only."""
import csv
from hashlib import sha256
from pathlib import Path
from math import fsum, isfinite
from datetime import datetime

SOURCE=Path(__file__).resolve().parent.parent/'qt181-200'
PINS={
'replay2024.csv':'3e222d87523bf4e2c7336b13d09b36f5ac164f2d499810f7c21da7954519ad2e',
'replay2026.csv':'991d45e699970d8a9dd808592a60328417ea166eecf35a7097fa18342edfb52a',
'quotes_book.csv':'4457b9a537cc15c8d07ecc8ce754e113bbb73dc1e4d1b6db4726ca2a52210d38',
'quotes_pairs.csv':'127cec24767abce72ebeae35acae2490a4bf65df313b026bb2f00fb4c773d6c5',
'risk_log14.csv':'0d3a17467397ab91a16f50fe63d02021d18d262a82c023eed565ff46ad4cf48d',
'risk_log7.csv':'3c448586378615aed1c09dec0089f3321a23b33399c20008c6ec240d1b1058d5',
'risk195.csv':'9439e47685a54c45386f3a57b6f6b7dafc4f4d832b19eaa3eba76f869c9c7ee2'}
BASE=1000.


def rows(name):
    p=SOURCE/name
    if sha256(p.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError('revised ledger '+name)
    with p.open(newline='') as f:
        return list(csv.DictReader(f))


def net(a,b,f,bp):
    if not all(map(isfinite,(a,b,f,bp))) or min(a,b)<=0 or bp<0:
        raise ValueError('invalid execution')
    return (b-a-f-(a+b)*bp/10000)/a


def kelly(past):
    n=len(past)
    if n<30 or fsum(past)<=0:
        return 0.
    lo,hi=0.,1.
    for _ in range(52):
        f=(lo+hi)/2
        if fsum(r/(1+f*r) for r in past)>0:
            lo=f
        else:
            hi=f
    return lo*.25*n/(n+30)


def replay(trades,bp,method='full'):
    cash=peak=BASE
    dd=fees=paid=turn=largest=0.
    active=0
    history=[]
    for start,end,a,b,f in trades:
        if start>=end or (history and start<history[-1][0]):
            raise ValueError('overlap')
        size=1. if method=='full' else kelly([r for t,r in history if t<start])
        r=net(a,b,f,bp)
        volume=min(cash,BASE)*size
        traded=volume*(1+b/a)
        fees+=bp/10000*traded
        paid+=volume*f/a
        turn+=traded
        active+=volume>0
        largest=max(largest,volume)
        cash+=volume*r
        if cash<=0:
            raise ValueError('insolvent')
        peak=max(peak,cash)
        dd=max(dd,1-cash/peak)
        history.append((end,r))
    return dict(active=active,end=cash,dd_pct=100*dd,max_entry=largest,
                turnover=turn,fees=fees,funding_paid=paid)


def breakeven(trades):
    # At full capped size, wealth is increasing in prior capital and decreasing
    # in the common fee whenever the one-trade growth factor remains positive.
    if not trades:
        raise ValueError('empty')
    if replay(trades,0)['end']<BASE:
        return None
    lo,hi=0.,min(9999.,min(9999*(b-f)/(a+b) for _,_,a,b,f in trades))
    if replay(trades,hi)['end']>=BASE:
        raise ValueError('cost root not bracketed')
    for _ in range(48):
        mid=(lo+hi)/2
        if replay(trades,mid)['end']>=BASE:
            lo=mid
        else:
            hi=mid
    return lo


def accounts():
    for year in (2024,2026):
        data=rows(f'replay{year}.csv')
        for arm in ('all','btc'):
            subset=[r for r in data if arm=='all' or r['eligible']=='True']
            trades=[]
            for r in subset:
                trade=(datetime.fromisoformat(r['entry']),datetime.fromisoformat(r['exit']),
                       *[float(r[k]) for k in ('entry_px','exit_px','funding')])
                for bp in (7,14):
                    if abs(net(*trade[2:],bp)-float(r[f'r{bp}']))>1e-10:
                        raise ValueError('return mismatch')
                trades.append(trade)
            threshold=breakeven(trades)
            for bp in (7,14):
                for method in ('full','kelly'):
                    yield dict(year=year,arm=arm,n=len(trades),bp=bp,method=method,
                        **replay(trades,bp,method),break_even_bp=threshold if method=='full' else None)


def depth():
    book={(r['signal'],r['side']):r for r in rows('quotes_book.csv')}
    for r in rows('quotes_pairs.csv'):
        t=r['signal']
        ask,bid=book[t,'buy'],book[t,'sell']
        a,b=float(ask['best_ask_price']),float(bid['best_bid_price'])
        limit=a*min(float(ask['best_ask_qty']),float(bid['best_bid_qty']))
        covered=limit>=BASE
        if covered!=(r['covered']=='True'):
            raise ValueError('quote coverage')
        values={}
        for bp in (7,14):
            expected=r[f'quote_net{bp}']
            pnl=BASE*net(a,b,float(r['funding_per_unit']),bp) if covered else None
            if (not covered and expected) or (covered and abs(pnl-float(expected))>1e-7):
                raise ValueError('quote mismatch')
            values[f'pnl{bp}']=pnl
        yield dict(signal=t,top_level_limit=limit,covered=covered,**values)


def shared():
    for row in rows('risk195.csv'):
        if row['guard']!='True':
            continue
        log=rows('risk_log'+row['bp']+'.csv')
        end=BASE+fsum(float(r['pnl']) for r in log)
        peak=max(float(r['reserved']) for r in log)
        fraction=max(float(r['reserved'])/float(r['nav']) for r in log)
        if fraction>.25000001 or abs(end-float(row['end']))>1e-5:
            raise ValueError('capital discrepancy')
        yield dict(bp=row['bp'],n=row['trades'],peak_reserved=peak,peak_pct=100*fraction,
                   end=end,peak_divided_by_cap=peak/.25)


def save(name,source):
    out=list(source)
    with Path(__file__).with_name(name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n')
        writer.writeheader()
        for row in out:
            writer.writerow({k:format(v,'.10g') if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    save('capital.csv',accounts())
    save('capital_depth.csv',depth())
    save('capital_shared.csv',shared())

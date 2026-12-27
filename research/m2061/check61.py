"""Independent Decimal reconstruction of #2935 from frozen candidate terms.

No calls into the strategy ledger. Recompute closed PnL and open reserves
on demand from all earlier sales, including scheduled partial exits.
"""
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
import sys

INPUT = '3acb6fcfe2ff35ab06e82376d63290bd5638a34e2fdf61b27f97d83160cb9115'
WINDOWS = {'early': (1643414400000,1704067200000),
           'OKX': (1706486400000,1796083200000)}
MODES = ('fixed','limit','cash','full')
SOLO, ROT = 'algo_half','183_half'
START = D(500)
HALF = D('0.5')


def split_lots(first, second, capacity):
    """Two-way Hamilton allocation. Equal remainders favor standalone ALGO."""
    if any(type(n) is not int or n < 0 for n in (first,second,capacity)):
        raise ValueError('invalid lot count')
    total = first + second
    if total <= capacity:
        return first,second
    solo,remainder = divmod(first*capacity,total)
    solo += int(remainder*2 >= total)
    return solo,capacity-solo


def account(sales, name, t, fee):
    cash = START + sum(pnl for (book,_,end,_),(_,pnl) in sales.items()
                       if book == name and end <= t)
    if cash <= 0:
        raise ValueError('insolvent')
    open_legs = [(sym,size) for (book,_,end,sym),(size,_) in sales.items()
                 if book == name and end > t]
    return (min(START,cash)/(1+fee),sum((n for _,n in open_legs), D(0)),
            {symbol for symbol,_ in open_legs})


def ledger(mode, period, bp, algo, longs, changes):
    if mode not in MODES or bp not in (7,14):
        raise ValueError('scenario')
    lower, upper = WINDOWS[period]
    fee = D(bp)/10000
    sales = {}
    candidates = [(r[0], k, r) for k,records in enumerate((algo,longs)) for r in records]
    for t,kind,row in sorted(candidates):
        if not lower <= t < row[1] < upper:
            raise ValueError('locked or unordered')
        ret = row[2 if bp == 7 else 3]
        if kind:
            capital,used,symbols = account(sales,ROT,t,fee)
            if symbols - {'ALGO'}:
                continue
            size = min(capital if mode == 'full' else capital/2,capital-used)
            if size > 0:
                sales[ROT,t,row[1],row[4]] = size,size*ret
            continue
        lot = 10*row[4]
        requests = []
        committed = D(0)
        for book in (SOLO,ROT):
            cap,used,symbols = account(sales,book,t,fee)
            if 'ALGO' in symbols:
                committed += sum(size for (b,_,end,s),(size,_) in sales.items()
                                 if b==book and s=='ALGO' and end>t)
                requests.append(0)
            elif book == ROT and mode in ('cash','full'):
                requests.append(0)
            else:
                target = cap if book == SOLO else cap/2
                requests.append(int(max(D(0),min(target,cap-used))//lot))
        if mode == 'limit':
            requests = split_lots(*requests,int((START-committed)//lot))
        for book,n in zip((SOLO,ROT),requests):
            if n and str(t) in changes:
                early,short_ret,fraction = changes[str(t)]
                if not t < early < row[1] or fraction not in (1,HALF):
                    raise ValueError('sale')
                closed = int(n*fraction)
                if closed:
                    size = lot*closed
                    sales[book,t,early,'ALGO'] = size,size*short_ret
                n -= closed
            if n:
                size = lot*n
                sales[book,t,row[1],'ALGO'] = size,size*ret
    return sales


def compare(expected, path):
    unseen = dict(expected)
    with Path(path).open() as stream:
        for row in csv.DictReader(stream):
            key = (row['era'],int(row['bp']),row['base'],int(row['entry']),
                   int(row['exit']),row['symbol'])
            if key not in unseen:
                raise ValueError(('unexpected or duplicate',key))
            values = unseen.pop(key)
            for column,ref in zip(('size','pnl'),values):
                x = D(row[column])
                if not x.is_finite() or abs(ref-x)>D('0.000001'):
                    raise ValueError((key,column,ref,x))
    if unseen:
        raise ValueError(('missing rows',len(unseen)))


def check(inputs, baseline, directory):
    raw = Path(inputs).read_bytes()
    if sha256(raw).hexdigest()!=INPUT:
        raise ValueError('snapshot')
    scenarios = json.loads(raw,parse_float=D)
    for mode in MODES:
        data = {}
        for case in scenarios:
            sales = ledger(mode,*case)
            data.update({(*case[:2],*k):v for k,v in sales.items()})
        if mode == 'fixed':
            compare(data,baseline)
        compare(data,Path(directory)/(mode+'.csv'))
        print(mode,len(data),'sales matched')


if __name__ == '__main__':
    check(*sys.argv[1:])

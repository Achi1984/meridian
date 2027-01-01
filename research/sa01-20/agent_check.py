"""SA20. Pass Claude and Copilot reference directories as arguments."""
import sys
import json
from pathlib import Path
from decimal import Decimal as D
from sa_mt import settle
from sa_algo import first

def compare(claude,copilot):
    sys.path[:0]=[claude,copilot]
    from futures_roll import roll_pnl
    from reference import first_book_vwap
    for direction,q in [('long',2),('short',-2)]:
        expected=roll_pnl(direction,2,10,10,[-5,10],10,15,16)
        nav=1000.
        for a,b,n,m,x,y,z in [('A','A',0,q,10,10,10),('A','A',q,q,10,-5,-5),
                               ('A','B',q,q,-5,10,15),('B','B',q,0,15,16,16)]:
            nav=settle(nav=nav,old_contract=a,new_contract=b,qty=n,next_qty=m,
                       multiplier=10,prior_mark=x,old_close=y,new_close=z,
                       fee_bps=12,financing_paid=0)['nav']
        if abs(nav-1000-float(expected['net']))>1e-9:
            raise ValueError(direction)
        print(direction,expected)
    books=json.loads(Path('books.json').read_text())
    for b in books:
        n=int(D(1000)/(10*D(b['asks'][0][0])))
        for side,key in [('buy','asks'),('sell','bids')]:
            ref=first_book_vwap([dict(b,received_ms=b['received'])],
                                received_at_ms=b['request'],side=side,quantity=n)
            if abs(ref['vwap']-float(first([b],b['request'],key,n)))>1e-12:
                raise ValueError(b['request'])
    print(len(books)*2,'VWAP checks')

if __name__=='__main__':
    compare(*sys.argv[1:])

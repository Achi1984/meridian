"""IN09. Structural checks on supplied evidence only. No network or pricing model."""
from decimal import Decimal
from budget import need
def inspect(event,rows):
    cutoff=1796083200000
    def ms(x):return type(x)==int and 0<x<cutoff
    need(event['source'] and event['rights_confirmed'] is True and event['complete'] is True,'source or coverage')
    start,seen,end=(event[k] for k in ('published','received','window_end'))
    need(all(map(ms,(start,seen,end))) and start<=seen<end,'event')
    need(rows and event['feed']=='sip' and event['ticker']=='IEF','feed')
    prev=0
    for r in rows:
        t=r['ts']
        need(ms(t) and seen<t<=end and t>prev,'sequence')
        bid,ask=map(Decimal,(r['bid'],r['ask']))
        need(bid.is_finite() and ask.is_finite() and 0<bid<=ask,'quote')
        need(all(type(r[k])==int and r[k]>0 for k in ('bid_size','ask_size')),'size')
        prev=t
    return dict(rows=len(rows),release=False)

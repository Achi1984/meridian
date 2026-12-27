"""Rejection checks on artificial evidence only. No acquisition or authorization."""
from blind import START
from availability import HOUR, eligible
from math import isfinite

def funding_ok(planned, events):
    """One full dummy UTC day, one symbol. Fields: settlement, actual rate."""
    expected = tuple(START+h*HOUR for h in (0,8,16))
    return (type(planned) is tuple and all(type(t) is int for t in planned)
            and planned == expected and type(events) is tuple and len(events)==3
            and all(type(row) is tuple and len(row)==2 and type(row[0]) is int
                    and row[0]==t and type(row[1]) is float and isfinite(row[1])
                    for row,t in zip(events,expected)))

def evidenced(kind, clock, *, trades=None, credit=None, venue=None, listing=None):
    if not eligible(kind,**clock):
        return False
    if kind=='cash':
        return (type(credit) is int and clock['event']==credit
                and credit<=clock['published'])
    if kind=='fx_hour':
        return type(trades) is int and trades>0
    return (type(venue) is str and type(listing) is str and
            venue in ('DUMMY_A','DUMMY_B') and venue==listing)

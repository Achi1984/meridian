"""Offline gate for point-in-time market order quantity evidence, UTC milliseconds.
All quantities in underlying units. One row per effective interval and order purpose.
"""
import csv
from decimal import Decimal
from pathlib import Path

def load():
    with Path(__file__).with_name('historical.csv').open() as f:
        return list(csv.DictReader(f))

def check(rows,venue,coin,ms,purpose,units,price):
    matching=[r for r in rows if (r['venue'],r['coin'],r['purpose'])==(venue,coin,purpose)
              and int(r['start_ms'])<=ms<int(r['end_ms']) and int(r['published_ms'])<=ms]
    if len(matching)!=1: return 'missing_or_ambiguous'
    r=matching[0]
    if not r['source'].strip() or r['allowed']!='yes': return 'unproven'
    step,minimum,maximum,value,q,p=map(lambda x: Decimal(str(x)),(
        r['step'],r['minimum'],r['maximum'],r['min_value'],units,price))
    if not all(x.is_finite() and x>0 for x in (step,minimum,maximum,q,p)) or not value.is_finite() or value<0:
        raise ValueError('bad filter')
    if not minimum<=q<=maximum or q%step or q*p<value: return 'quantity_rejected'
    return 'covered'

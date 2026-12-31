"""TS69. Fixed seven-day UTC windows after issue creation, one series at a time."""
from minutes import ms
import math
START=ms('2026-12-31T07:14:09Z')
WEEK=604800000

def forward(records,asof,rules):
    if asof<START or not rules:
        raise ValueError('invalid cutoff or rules')
    expected=set(range(START,asof-WEEK+1,WEEK))
    seen={}
    for row in records:
        t=row['start']
        if (t not in expected or t in seen or row['end']!=t+WEEK
            or row['rules']!=rules or row['complete'] is not True
            or not math.isfinite(row['net']) or row['unverified_legs']!=0):
            raise ValueError('ineligible week')
        seen[t]=row['net']
    if set(seen)!=expected:
        raise ValueError('missing week')
    return dict(weeks=len(seen),net=math.fsum(seen.values()) if seen else None)

"""SA56–58. Audit MT snapshots as supplied. No execution or history changes."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from math import fsum
import json
from sa_mt import PINS, audit, number

MARKETS = ('BTC','ETH','SOL','XAU','XAG','CL','SPY','QQQ','EWY')


def inspect(snapshots):
    unique = []
    previous = None
    for s in snapshots:
        t = datetime.fromisoformat(s['asOf'])
        if t.utcoffset() is None or (previous and t < previous):
            raise ValueError('asOf order')
        if previous == t:
            if unique[-1] != s:
                raise ValueError('conflicting same-time data')
            continue
        days = [d for d,_ in s['curve']]
        if not days or days != sorted(set(days)) or set(s['weights']) != set(MARKETS):
            raise ValueError('curve or market set')
        unique.append(s)
        previous = t
    if not unique:
        raise ValueError('no snapshots')
    revisions = audit(unique)
    latest = unique[-1]
    end = previous.astimezone(timezone.utc).date()
    start = date.fromisoformat(latest['firstAllocation'])
    if start >= end:
        raise ValueError('no calendar interval')
    # Daily UTC labels are diagnostic slots, not proof of trading sessions.
    days = [(start+timedelta(days=i)).isoformat() for i in range((end-start).days)]
    visible = dict(latest['curve'])
    gaps = [d for d in days if d not in visible]
    settled = set(d for d in days if d in visible and
                  all(latest.get('finalByMarket',{}).get(d,{}).get(m) is True for m in MARKETS))
    slots = list(zip(days,days[1:]))
    expected = {(a,b,m) for a,b in slots for m in MARKETS}
    records = {}
    # Explicit, signed account-currency payments, including confirmed zeros.
    for r in latest.get('financingIntervals',[]):
        k = (r['from'],r['to'],r['instrument'])
        if k not in expected or k in records:
            raise ValueError('unknown, pending or duplicate interval')
        records[k] = number(r['paid'])
    complete = bool(expected) and not gaps and len(settled)==len(days) and set(records)==expected
    return dict(as_of=latest['asOf'], distinct_snapshots=len(unique),
                duplicate_snapshots=len(snapshots)-len(unique),
                revisions=revisions['revisions'],prior_day_revisions=revisions['prior_day_revisions'],
                elapsed_utc_dates=len(days), missing_curve_dates=gaps,
                unconfirmed_calendar_dates=sorted(set(days)-settled),
                pending_today=end.isoformat() if end.isoformat() in visible else None,
                expected_cells=len(expected), recorded_cells=len(records),
                confirmed_zero_cells=sum(v==0 for v in records.values()),
                missing_by_market={m:sum((a,b,m) not in records for a,b in slots) for m in MARKETS},
                interval_coverage=[dict(start=a,end=b,confirmed_endpoints=a in settled and b in settled,
                                        records=sum((a,b,m) in records for m in MARKETS)) for a,b in slots],
                financing_paid=fsum(records.values()) if complete else None,
                corrected_historical_net=None)


def report():
    snaps=[]
    for name,pin in {**PINS,'mtlatest.json':PINS['now.json']}.items():
        raw=Path(name).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError('pin mismatch '+name)
        snaps.append(json.loads(raw))
    return inspect(snaps)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))

"""SA31–35. Read-only evidence audit and dated linear futures ledger."""
from datetime import date
import json
from hashlib import sha256
from pathlib import Path
from sa_mt import PINS, audit, number, settle

GROUPS = {'ETF': ('SPY','QQQ','EWY'), 'futures': ('XAU','XAG','CL'),
          'crypto': ('BTC','ETH','SOL')}


def exposure(w):
    if set(w) != {m for group in GROUPS.values() for m in group}:
        raise ValueError('incomplete market set')
    long = sum(max(number(v),0) for v in w.values())
    shorts = {g: round(100*sum(max(-w[m],0) for m in symbols),6)
              for g,symbols in GROUPS.items()}
    short = sum(shorts.values())
    return dict(long_pct=round(100*long,6), short_abs_pct=round(short,6),
                gross_pct=round(100*long+short,6), net_pct=round(100*long-short,6),
                short_abs_pct_by_group=shorts,
                illustrative_etf_borrow_usd_per_day_per_1000_at_1pp_pa=round(
                    1000*shorts['ETF']/100*.01/365,10))


def ledger(rows, days, expiries, multiplier, capital):
    """Single root, signed integral contracts. Caller supplies complete settlement
    calendar, contract ID to expiry map, explicit financing per interval and
    executable marks. Starts and ends flat. No cross-contract price return.
    """
    if not days or list(days)!=sorted(set(days)) or [r.get('day') for r in rows]!=list(days):
        raise ValueError('calendar gap or duplicate')
    if not expiries or len(set(expiries.values()))!=len(expiries):
        raise ValueError('ambiguous expiry')
    prev,qty,mark,balance=None,0,None,number(capital)
    gross=fees=financing=0.
    rolls=0
    for r in rows:
        day=date.fromisoformat(r['day'])
        a,b=r.get('old'),r.get('new')
        if a not in expiries or b not in expiries or (prev and prev!=a):
            raise ValueError('unknown contract or discontinuity')
        expiry=date.fromisoformat(expiries[a])
        if day>expiry or date.fromisoformat(expiries[b])<expiry:
            raise ValueError('expired or reverse roll')
        target=r.get('target')
        if type(target)!=int or (a!=b and not qty) or (a==b and day==expiry and target):
            raise ValueError('invalid position')
        paid=number(r.get('financing_paid'))
        price=number(r.get('old_close'))
        z=settle(nav=balance,old_contract=a,new_contract=b,qty=qty,next_qty=target,
                 multiplier=multiplier,prior_mark=price if mark is None else mark,
                 old_close=price,new_close=r.get('new_close'),fee_bps=r.get('fee_bps'),
                 financing_paid=paid)
        gross+=z['gross']
        fees+=z['fees']
        financing+=paid
        rolls+=a!=b
        prev,qty,mark,balance=b,target,r['new_close'],z['nav']
    if qty:
        raise ValueError('open position')
    return dict(gross=gross, fees=fees, financing_paid=financing,
                net=balance-capital, rolls=rolls)


def report():
    snapshots=[]
    for name,pin in PINS.items():
        raw=Path(name).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError('unexpected snapshot')
        snapshots.append(json.loads(raw))
    coverage=audit(snapshots)
    return dict(model_weights_only=[
        dict(as_of=s['asOf'], orders=s['orders'], model_return_pct=s['returnPct'],
             reported_costs_pct=s['costsPct'], **exposure(s['weights'])) for s in snapshots],
        fields_present=sorted(set.intersection(*(set(s) for s in snapshots))),
        curve_days=len(coverage['first_observed']), verified_days=len(coverage['verified_closes']),
        revisions=len(coverage['revisions']), corrected_historical_net=None,
        missing_evidence=['dated futures quantities, expiries and marks',
                          'fills on both sides of each roll and fees by execution',
                          'signed financing, ETF borrow and crypto funding by period',
                          'confirmed final prices and calendar for each market'],
        sensitivity_only='Rounded ETF short model weights, +1 percentage point annual borrow, ACT/365. No extrapolation across dates.')


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))

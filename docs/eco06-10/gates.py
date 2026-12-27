"""ECO10. Evidence gaps are vetoes; no branch authorizes execution."""
from dataclasses import dataclass, fields

@dataclass(frozen=True)
class Evidence:
    exact_signal:bool=False
    causal_entry:bool=False
    timed_exit:bool=False
    matched_depth_both_legs:bool=False
    complete_quantity:bool=False
    confirmed_costs:bool=False
    risk_budget_proven:bool=False
    dual_replay:bool=False

def verdict(ev):
    if type(ev)!=Evidence:raise ValueError('schema')
    gaps=[f.name for f in fields(ev) if getattr(ev,f.name) is not True]
    return dict(state='LOCKED',gaps=gaps,technical='BLOCKED' if gaps else 'REVIEW_ONLY',
                financial='UNPROVEN',activation=False)

def assess(rows):
    if not rows:raise ValueError('empty')
    result={}
    for book in sorted({x['book'] for x in rows}):
        rr=[x for x in rows if x['book']==book]
        # A job log does not establish a signal time. No exchange receipts or
        # executable book pairs are contained in either pinned journal.
        ev=Evidence(exact_signal=all(x['proof']=='signal' for x in rr),
                    causal_entry=all(x['proof']=='signal' and x['delay_ms']==0 for x in rr))
        result[book]=verdict(ev)
    return result

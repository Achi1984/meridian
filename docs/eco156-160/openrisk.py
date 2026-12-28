"""ECO159. Static preflight on integer monetary units. No writes or executable authority."""
def _assess(state,terms,marks,now,max_age,proposed_risk):
    def natural(n):return type(n) is int and n>0
    if not all(map(natural,(now,max_age,proposed_risk))) or now<state['last'] or now>=1798758000000:
        return False
    opened={k:x['open'] for k,x in state['orders'].items() if x['open']}
    if set(opened)!=set(marks) or set(opened)!=set(terms):return False
    charge=0
    for k,n in opened.items():
        r=terms[k]
        stamp,price=marks[k]
        if (r.token!=k or type(r.side)!=int or r.side not in (-1,1) or
            not all(map(natural,(stamp,price,r.unit,r.loss,n))) or
            not r.event<=stamp<=now or now-stamp>max_age):return False
        # The existing reserve already includes loss and exit fee per lot.
        charge+=n*max(0,r.side*(r.unit-price)-r.loss)
    return state['remaining']>=charge+proposed_risk

def assess(state,terms,marks,now,max_age,proposed_risk):
    """Terms and state must be obtained from the same verified journal snapshot."""
    try:
        return _assess(state,terms,marks,now,max_age,proposed_risk)
    except (AttributeError,KeyError,ValueError,TypeError,OverflowError):
        return False

def preflight(raw,pin,limits,candidate,marks,max_age):
    """Check proposed ticket as well as market losses on a disposable replay."""
    from contextlib import closing
    from pathlib import Path
    import sys,json,sqlite3
    root=Path(__file__).resolve().parents[1]
    sys.path[:0]=[str(root/x) for x in ('end155','eco151-155')]
    from recovery import Request,replay
    try:
        with closing(replay(raw,pin,limits)) as ref:
            state=ref.state()
            if candidate['action']!='reserve' or not ref.apply(**candidate):return False
            terms={x.token:x for ev in json.loads(raw)['events'] if ev['action']=='reserve'
                   for x in [Request(**ev['request'])] if state['orders'][x.token]['open']}
            return assess(state,terms,marks,candidate['ts'],max_age,ref.state()['risk']-state['risk'])
    except (AttributeError,KeyError,ValueError,TypeError,OverflowError,sqlite3.Error):
        return False

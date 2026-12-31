"""QF75–76 paired, observed shadow accounting. No orders or external imports.

Each step consumes one complete, contemporaneous minute. The source must
provide cumulative *closed* net including execution costs/funding, a stable
original model entry and a mark. A model exit settles on first observation.
No backfilling, synthetic fills, or estimates from open account equity.
A pre-existing position on first observation is tracked for EWMA only.
A gap invalidates this instance. Never stitch a fresh instance onto a gap.
"""
import math

MINUTE = 60000
WEEK = 7 * 1440 * MINUTE
FIRST = 1799020800000
CAP = 10 / .055
# QF31 allocation.csv (SHA256 fce78a614665696a7bae417e027af1e9779cfdebec635071b6de83bcc18c5ef9)
# Original nominal, closure count, cumulative closed net and EWMA variance
# after all 39 exits in receipt order. v0=.01**2, lambda=.94.
SEED = {
    'ALGO-120': (1000., 9, 68.41850028499292, .00014013093560984218),
    'ALGO-240': (1000., 8, 41.69814766414814, .00015569180014153401),
    'WLD': (100., 22, 6.498808765538539, .0008746416534889551),
}
ARMS = tuple(SEED)


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def update(v, net, arm):
    value = .94*v + .06*(net/SEED[arm][0])**2
    if not math.isfinite(value) or value <= 0:
        raise ValueError('invalid variance')
    return value


def asset(arm):
    return arm.split('-')[0]


def allocate(requests, held, grouped):
    """Same-start batch only. Each held slice is released separately."""
    free = CAP - math.fsum(held.values())
    if free < 1e-8:
        return {}
    batches = {}
    occupied = {asset(k) for k in held}
    for arm, amount in requests.items():
        key = asset(arm) if grouped else arm
        if not grouped or key not in occupied:
            batches.setdefault(key, {})[arm] = amount
    if not batches:
        return {}
    demand = {k:max(v.values()) for k,v in batches.items()}
    scale = min(1., free/math.fsum(demand.values()))
    return {arm:scale*demand[k]*size/math.fsum(batch.values())
            for k,batch in batches.items() for arm,size in batch.items()}


def account(positions, held, market, grouped):
    arms = {}
    for arm in ARMS:
        n,lot,pnl = held.get(arm,0.),None,0.
        if n:
            start,side,entry = positions[arm]
            lot = f'{asset(arm) if grouped else arm}-{start}'
            pnl = side*n*(market[arm]['mark']/entry-1)
            if not math.isfinite(pnl):
                raise ValueError('invalid mark PnL')
        arms[arm] = dict(nominal=n,lot=lot,mark_pnl=pnl)
    algo = arms['ALGO-120']['mark_pnl'] + arms['ALGO-240']['mark_pnl']
    wld = arms['WLD']['mark_pnl']
    total = algo + wld
    if not math.isfinite(total):
        raise ValueError('invalid portfolio PnL')
    return arms,total,min(algo,wld,total)<=-10


class Pair:
    """Optional history maps each arm to ordered net exits after QF31.

    Accept only fully verified, consecutive pre-start exits. Feed the first
    forward row at FIRST for the first eligible week. No pre-start profits.
    """
    def __init__(self, history=None):
        self.last = None
        self.failed = False
        self.previous = {}
        self.variance = {}
        for arm,(_,count,net,v) in SEED.items():
            for value in (history or {}).get(arm,[]):
                if not finite(value):
                    raise ValueError('invalid pre-start exit')
                count += 1
                net += value
                v = update(v,value,arm)
            self.previous[arm] = (count,net,None)
            self.variance[arm] = v
        self.balance = dict(U=1000.,G=1000.)
        self.opening = dict(self.balance)
        self.equity = dict(self.balance)
        self.held = {'U':{},'G':{}}
        self.locked = {'U':False,'G':False}

    def step(self,row):
        if self.failed:
            raise ValueError('discontinuous series')
        try:
            return self._step(row)
        except (ValueError,TypeError,KeyError,OverflowError,AttributeError) as err:
            self.failed = True
            raise ValueError('unverified shadow minute: '+str(err)) from err

    def _step(self,row):
        t,ex,rx = row['ms'],row['exchange_ms'],row['received_ms']
        market = row['arms']
        if (any(type(x)!=int for x in (t,ex,rx)) or t%MINUTE or
                not t<=ex<=rx<t+MINUTE or row['quality'] is not True or
                not isinstance(row['source'],str) or not row['source'].strip() or
                set(market)!=set(ARMS) or self.last is not None and t!=self.last+MINUTE):
            raise ValueError('incomplete or late observation')
        if market['ALGO-120']['mark']!=market['ALGO-240']['mark']:
            raise ValueError('different ALGO marks')
        positions,closed,requests = {},{},{}
        for arm in ARMS:
            before,base,old = self.previous[arm]
            s = market[arm]
            count,net,p = s['closed'],s['net'],s['position']
            if (not finite(s['mark']) or s['mark']<=0 or type(count)!=int or
                    not finite(net) or count-before not in (0,1)):
                raise ValueError('bad mark or missing ledger')
            if p is not None:
                if 'qty' in p and (not finite(p['qty']) or not finite(p['entry']) or
                                   not math.isclose(p['qty']*p['entry'],SEED[arm][0],abs_tol=.001)):
                    raise ValueError('changed original nominal')
                p = p['start'],p['side'],p['entry']
                if (type(p[0])!=int or p[0]<=0 or p[0]>rx or
                        not finite(p[1]) or p[1] not in (-1,1) or
                        not finite(p[2]) or p[2]<=0):
                    raise ValueError('invalid position')
            if count!=before:
                if old is None or (p is not None and p[0]<=old[0]):
                    raise ValueError('unobserved round trip')
                closed[arm] = net-base
                old = None
            elif (not math.isclose(net,base,rel_tol=0,abs_tol=1e-9)
                  or old is not None and p!=old):
                raise ValueError('unexplained ledger movement')
            if p and not old:
                if p[0]<t:
                    if self.last is not None:
                        raise ValueError('late entry')
                else:
                    # Only variance known before this minute can size its entries.
                    requests[arm] = SEED[arm][0]*min(1.,.01/math.sqrt(self.variance[arm]))
            positions[arm] = p
            self.previous[arm] = count,net,p
        if len({positions[k][0] for k in requests})>1:
            raise ValueError('cannot merge asynchronous starts')
        if (all(a in requests for a in ARMS[:2]) and
                positions[ARMS[0]][1:]!=positions[ARMS[1]][1:]):
            raise ValueError('ambiguous simultaneous ALGO entry')
        result = dict(ms=t,exchange_ms=ex,received_ms=rx,source=row['source'],
                      rules='QF61-v1',quality=True)
        for k in ('U','G'):
            if (t-FIRST)%WEEK==0:
                self.opening[k] = self.equity[k]
            held,locked = self.held[k],self.locked[k]
            for arm,delta in closed.items():
                self.balance[k] += delta*held.pop(arm,0.)/SEED[arm][0]
            _,_,hit = account(positions,held,market,k=='G')
            entries = {} if locked or hit else allocate(requests,held,k=='G')
            held.update(entries)
            arms,pnl,hit = account(positions,held,market,k=='G')
            self.locked[k] = (locked or hit) and bool(held)
            self.equity[k] = self.balance[k]+pnl
            if not math.isfinite(self.equity[k]):
                raise ValueError('invalid equity')
            result[k] = dict(ms=t,source=row['source'],rule_id='QF61-v1-'+k,
                             opening_equity=self.opening[k],prior_lock=locked,
                             balance=self.balance[k],cash_flow=0,new_entry=bool(entries),arms=arms)
        for arm,delta in closed.items():
            self.variance[arm] = update(self.variance[arm],delta,arm)
        self.last = t
        return result

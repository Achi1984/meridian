"""Synthetic buy-side IOC ledger. Single writer, in memory. No broker or strategy."""
from dataclasses import dataclass, field

CAP = 1_000_000_000  # micro USDT
LOT_TICK = 100       # 10 synthetic units x 10 micro USDT
def require(ok, why):
    if not ok:
        raise ValueError(why)

def integer(n, low=1, high=10**12):
    require(type(n) is int and low <= n <= high, 'invalid integer')

def fee(ticks, bp):
    return (ticks * LOT_TICK * bp + 9999) // 10000

@dataclass(frozen=True)
class Plan:
    lots: int
    limit: int
    max_bp: int
    reserve_per_lot: int

def plan(available, request, limit, max_bp):
    integer(available, 0, CAP)
    integer(request)
    integer(limit)
    integer(max_bp, 0, 10000)
    worst = limit * LOT_TICK + fee(limit, max_bp)
    return Plan(min(request, available // worst), limit, max_bp, worst)

@dataclass
class Record:
    order: Plan
    fills: dict = field(default_factory=dict)
    filled: int = 0
    value: int = 0
    fees: int = 0
    final: bool = False

    @property
    def held(self):
        return 0 if self.final else (self.order.lots-self.filled)*self.order.reserve_per_lot

    @property
    def status(self):
        if not self.order.lots:return 'BUDGET'
        if not self.final:return 'PENDING'
        if not self.filled:return 'EMPTY'
        return 'FULL' if self.filled == self.order.lots else 'PARTIAL'

class Ledger:
    def __init__(self, budget):
        integer(budget,0,CAP)
        self.budget = budget
        self.records = {}
        self.blocked = False

    @property
    def available(self):
        return self.budget-sum(r.held+r.value+r.fees for r in self.records.values())

    def reserve(self, key, request, limit, max_bp):
        require(not self.blocked, 'blocked')
        integer(key)
        require(key not in self.records, 'duplicate order')
        p = plan(self.available, request, limit, max_bp)
        self.records[key] = Record(p, final=not p.lots)
        return p

    def _record(self, key):
        integer(key)
        require(key in self.records, 'unknown order')
        return self.records[key]

    def fill(self, key, seq, ticks, lots, bp):
        # A conflicting receipt stops further reservations. Never silently retry.
        try:
            r = self._record(key)
            integer(seq)
            integer(ticks,1,r.order.limit)
            integer(lots)
            integer(bp,0,r.order.max_bp)
            item = ticks,lots,bp
            if seq in r.fills:
                require(r.fills[seq]==item,'conflicting receipt')
                return
            require(not r.final and seq==len(r.fills)+1,'late or missing receipt')
            require(r.filled+lots<=r.order.lots,'overfill')
            r.fills[seq]=item
            r.filled+=lots
            r.value+=ticks*LOT_TICK*lots
            r.fees+=fee(ticks,bp)*lots
        except ValueError:
            self.blocked=True
            raise

    def finish(self, key, count, filled, value, fees, *, terminal):
        # A timeout is not a terminal acknowledgement.
        try:
            r = self._record(key)
            require(type(terminal) is bool, 'invalid terminal flag')
            if not terminal:return
            for x in (count,filled,value,fees):integer(x,0)
            require((count,filled,value,fees)==(len(r.fills),r.filled,r.value,r.fees),'reconcile')
            require(not self.blocked,'blocked')
            r.final=True
        except ValueError:
            self.blocked=True
            raise

def simulate(budget,request,limit,max_bp,actual_bp,asks):
    ledger=Ledger(budget)
    p=ledger.reserve(1,request,limit,max_bp)
    integer(actual_bp,0,max_bp)
    require(type(asks) in (tuple,list),'invalid ladder')
    prev=0
    for level in asks:
        require(type(level) in (tuple,list) and len(level)==2,'invalid level')
        ticks,lots=level
        integer(ticks)
        integer(lots)
        require(ticks>prev,'unsorted ladder')
        prev=ticks
    r=ledger.records[1]
    for seq,(ticks,lots) in enumerate(asks,1):
        if ticks>limit or r.filled==p.lots:break
        ledger.fill(1,seq,ticks,min(lots,p.lots-r.filled),actual_bp)
    ledger.finish(1,len(r.fills),r.filled,r.value,r.fees,terminal=True)
    require(ledger.available>=0,'budget violation')
    return r

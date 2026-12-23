"""Paired counterfactual. Only the base Maker supplies order opportunities."""
import logging
from math import floor
from engine import LOT, MAX_AGE, STOP, FEE, SLIP, executable, fill, InsufficientDepth
from maker import Maker, MAKER_FEE


def lots(qty, lot):
    return floor(qty / lot + 1e-9)


def depth(e, direction):
    return sum(size for _, size in e["bids" if direction == 1 else "asks"])


def size(order, history, equity):
    """Risk and base caps, plus 20% of the weakest of five exit books."""
    if equity <= 0:
        return 0
    d, px = order["d"], order["price"]
    lot = LOT[order["symbol"]]
    recent = list(history)[-5:]
    if len(recent) < 5 or not all(executable(e) for e in recent):
        return 0
    capacity = min(depth(e,d) for e in recent) * .20
    # Retain baseline's conservative cost buffer and add no leverage.
    risk = equity * .0025 / (px * (STOP + 2*(FEE+SLIP) + .0004))
    return lot * lots(min(capacity, risk, order["qty"]), lot)


class Depth:
    def __init__(self):
        self.cash = self.mark = self.day_start = 1000.
        self.fees = self.spread = self.slip = 0.
        self.trades = self.wins = self.filled = self.partial = 0
        self.skipped = self.reduced = 0
        self.cool = 0
        self.day = self.pos = self.pending = self.order = self.last = None
        self.paused = self.halted = False

    def _exit(self, e):
        p = self.pos
        d, q, lot = p["d"], p["qty"], LOT[p["symbol"]]
        count = lots(q,lot)
        avail = lots(depth(e,d),lot)
        n = min(count,avail)
        if self.pending == "trim":
            n = min(n, (count+1)//2, max(1,avail//4))
        if not n:
            return False
        actual = n*lot
        price, fee, spread, slip = fill(e,-d,actual)
        self.fees += fee
        self.spread += spread
        self.slip += slip
        p["booked"] += d*(price-p["entry"])*actual - fee
        if n == count:
            self.cash += p["booked"]
            self.wins += int(p["booked"] > 0)
            self.trades += 1
            self.pos = self.pending = None
            self.cool = e["ts"] + 30
            self.mark = self.cash
        else:
            p["qty"] = (count-n)*lot
            self.partial += 1
            if self.pending == "trim":
                self.pending = None
            # A residual mark is available only if the whole position fit.
            self.mark = None
        return True

    def observe(self, base, events, new_order, new_fill):
        ts = base.asof
        gap = self.last is not None and ts != self.last+1
        self.last = ts
        if self.day != ts//86400:
            self.day = ts//86400
            self.day_start = self.mark if self.mark is not None else self.cash
            self.paused = self.cash <= 0
        if gap:
            self.order = None
            if self.pos:
                self.pending = "gap"
        if new_order:
            o = base.order
            if o:
                qty = size(o,base.hist[o["symbol"]],self.cash)
                if self.pos or self.paused or ts-1 < self.cool or qty <= 0:
                    self.skipped += 1
                else:
                    self.reduced += int(qty < o["qty"] - LOT[o["symbol"]]/2)
                    self.order = dict(o,qty=qty)
        if self.order and new_fill:
            p = base.bot.pos
            qty = min(self.order["qty"],p["qty"])
            fee = qty*p["entry"]*MAKER_FEE
            self.fees += fee
            self.pos = dict(p, qty=qty, fee=fee, booked=-fee)
            self.filled += 1
        if not base.order:
            self.order = None
        p = self.pos
        if not p:
            return
        e = events[p["symbol"]]
        d = p["d"]
        if ts >= p["deadline"] or e["funding_ts"] > p["deadline"]:
            raise ValueError("unreconciled funding")
        p["deadline"] = min(p["deadline"],e["funding_ts"])
        if new_fill and p["ts"] == ts and not base.base_marked:
            self.mark = None
            return
        q = p["qty"]
        try:
            price, fee, _, _ = fill(e,-d,q)
            self.mark = self.cash + p["booked"] + d*(price-p["entry"])*q - fee
        except InsufficientDepth:
            self.mark = None
            # A partial mark must never be shown as whole-account PnL.
            price = e["bids" if d == 1 else "asks"][0][0]
        if self.mark is not None and self.mark <= .98*self.day_start:
            self.paused = True
        urgent = (self.paused or d*(price-p["stop"]) <= 0 or d*(price-p["target"]) >= 0
                  or ts-p["ts"] >= MAX_AGE-1 or p["deadline"]-ts <= 5)
        if self.pending and executable(e):
            # Execute only a previously scheduled exit. Liquidation at the
            # same book has the same total proceeds as all legs combined.
            whole_mark = self.mark
            if self._exit(e):
                if self.pos:
                    self.mark = whole_mark
                    if urgent:
                        self.pending = "exit"
                elif self.cash <= self.day_start * .98 or self.cash <= 0:
                    self.paused = True
                return
        if urgent:
            self.pending = "exit"
        elif not self.pending and depth(e,d) < 2*q:
            self.pending = "trim"

    def report(self, base):
        p = self.pos
        state = ("Datenstopp" if self.halted else "Offen" if p else
                 "Limit aktiv" if self.order else "Tageslimit" if self.paused else
                 "Vorlauf" if max(map(len,base.hist.values())) < 301 else
                 "Warten" if base.asof < self.cool or base.bot.pos else "Bereit")
        return dict(version=1,start=base.start,asof=base.asof,state=state,
                    net=None if self.halted or self.mark is None else round(self.mark-1000,6),
                    realized=round(self.cash-1000,6),baseRealized=round(base.bot.cash-1000,6),
                    fees=round(self.fees,6),trades=self.trades,wins=self.wins,
                    partialExits=self.partial,reduced=self.reduced,skipped=self.skipped,
                    filled=self.filled,qty=p["qty"] if p else 0,
                    symbol=p["symbol"] if p else None,side=p["side"] if p else None,
                    baseMarked=base.base_marked)


class PairedMaker(Maker):
    def __init__(self):
        super().__init__()
        self.depth_test = Depth()
        self.base_marked = True

    def observe(self, group):
        orders, filled = self.orders, self.filled
        super().observe(group)
        events = {e["symbol"]:e for e in group}
        self.base_marked = not self.thin
        if self.filled > filled:
            p = self.bot.pos
            e = events[p["symbol"]]
            stamp = "sellLowMs" if p["d"] == 1 else "buyHighMs"
            self.base_marked &= e.get("bookMs",0) > e.get(stamp,self.asof*1000)
        if not self.depth_test.halted:
            try:
                self.depth_test.observe(self,events,self.orders>orders,self.filled>filled)
            except Exception as exc:
                self.depth_test.halted = True
                logging.error("depth variant stopped: %s",type(exc).__name__)

    def summary(self):
        row = super().summary()
        if self.asof is not None:
            row["depth"] = self.depth_test.report(self)
        return row

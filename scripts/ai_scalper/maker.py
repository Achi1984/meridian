"""One paired maker/taker paper experiment on committed seconds only."""
from collections import Counter, deque
from math import floor, isfinite

from engine import (Bot, SYMS, LOT, STOP, TAKE, MAX_AGE, InsufficientDepth,
                    executable, fill, mid, signals, validate)
from sentinel import WINDOW, veto, _check_exit
from shadow import features

MAKER_FEE = .0002  # scenario, not the user's actual tier
TTL = 10


class Maker:
    def __init__(self):
        self.bot, self.taker = Bot("Maker"), Bot("Taker")
        self.hist = {s: deque(maxlen=WINDOW) for s in SYMS}
        self.start = self.asof = self.plan = self.order = self.sample = None
        self.orders = self.filled = self.partial = self.expired = self.cancelled = 0
        self.adverse = self.sampled = 0
        self.thin = False
        self.checks = Counter()
        self.observed_only = dict.fromkeys(SYMS, 0)

    def _cancel(self):
        if self.order:
            self.cancelled += 1
        self.order = self.plan = None

    def _plan(self, ts):
        # Same priority for both arms. No independent re-entry until BOTH flat.
        if (self.order or self.plan or self.thin or
                any(b.pos or b.paused or ts < b.cool for b in (self.bot, self.taker))):
            return
        for sym, h in self.hist.items():
            if len(h) != WINDOW:
                continue
            d = next((x for x in signals(h) if x), 0)
            if not d:
                continue
            self.checks["signals"] += 1
            reason = veto(h, d, self.bot) or veto(h, d, self.taker)
            if reason:
                self.checks["signal/" + reason] += 1
                continue
            e = h[-1]
            price = e["bids" if d == 1 else "asks"][0][0]
            self.plan = dict(symbol=sym, d=d, price=price)
            return

    def _submit(self, ts):
        plan, self.plan = self.plan, None
        s, d, price = plan["symbol"], plan["d"], plan["price"]
        h = self.hist[s]
        e = h[-1]
        reason = ("Funding" if e["funding_ts"] - ts <= MAX_AGE + TTL + 10
                  else veto(h, d, self.bot) or veto(h, d, self.taker))
        if reason:
            self.checks["submit/" + reason] += 1
            return
        probe = Bot("size")
        probe.cash = self.bot.cash
        probe.enter(e, d)
        reference = Bot("reference")
        reference.cash = self.taker.cash
        reference.enter(e, d)
        qty = min(probe.pos["qty"], reference.pos["qty"])
        entry = fill(e, d, qty)
        self.taker.costs(entry)
        self.taker.pos = dict(reference.pos, qty=qty, entry=entry[0], fee=entry[1],
                              stop=entry[0]*(1-d*STOP), target=entry[0]*(1+d*TAKE))
        self.orders += 1
        # The price was fixed at signal time. Never convert a cross to taker.
        if (price >= e["asks"][0][0] if d == 1 else price <= e["bids"][0][0]):
            self.cancelled += 1
            return
        self.order = dict(**plan, qty=qty, side="long" if d == 1 else "short",
                          until=ts+TTL, deadline=e["funding_ts"])

    def _match(self, ts, e):
        o = self.order
        d, price = o["d"], o["price"]
        if not executable(e) or e["funding_ts"] != o["deadline"]:
            self._cancel()
            return
        # Only the most aggressive opposite print level is counted. Never
        # infer queue depletion from a touch, quotes or total traded volume.
        key = "sellLow" if d == 1 else "buyHigh"
        trade = e.get(key)
        if trade and all(isfinite(x) and x > 0 for x in trade) and d*(price-trade[0]) > 0:
            lot = LOT[o["symbol"]]
            qty = min(o["qty"], floor(trade[1]/lot + 1e-9)*lot)
            if qty > 0:
                fee = price * qty * MAKER_FEE
                self.bot.fees += fee
                x = features(e, d)
                self.bot.pos = dict(symbol=o["symbol"], side=o["side"], d=d,
                                    qty=qty, entry=price, ts=ts, fee=fee,
                                    stop=price*(1-d*STOP), target=price*(1+d*TAKE),
                                    deadline=o["deadline"], x=x, forecast=self.bot.model.predict(x))
                self.sample = (ts+10, o["symbol"], price, d)
                self.filled += 1
                self.partial += int(qty < o["qty"] - lot/2)
                self.order = None  # cancel residual
                # A post-fill mark requires a strictly later snapshot.
                return e.get("bookMs", 0) <= e.get(key+"Ms", ts*1000)
        if ts >= o["until"]:
            self.expired += 1
            self.order = None

    def observe(self, group):
        ts = group[0]["ts"]
        events = {e["symbol"]: e for e in group}
        if len(group) != 3 or set(events) != set(SYMS):
            raise ValueError("incomplete")
        for e in group:
            validate(e)
            if e["ts"] != ts or (self.asof is not None and ts <= self.asof):
                raise ValueError("timestamp")
        if self.asof is not None and ts != self.asof+1:
            self._cancel()
            self.sample = None
            for s, h in self.hist.items():
                # Warm-up only. Missing timestamps, wrong asset, excessive
                # age or reconnection cannot bridge a break in this history.
                extra = events[s].get("makerHistory", [])
                if not (0 < len(extra) <= 2 and len(extra) == ts-self.asof-1):
                    h.clear()
                    continue
                for expected, obs in enumerate(extra, self.asof+1):
                    validate(obs)
                    if (obs["symbol"] != s or obs["ts"] != expected or executable(obs)
                            or not 0 < 1000*expected-obs["bookMs"] <= 750):
                        h.clear()
                        break
                    h.append(obs)
            for b in (self.bot, self.taker):
                b.pending = "Datenlücke" if b.pos else None
        self.start = self.start or ts
        self.asof = ts
        for s in SYMS:
            self.observed_only[s] += int(not executable(events[s]))
            self.hist[s].append(events[s])
        if self.sample and ts == self.sample[0]:
            _, s, px, d = self.sample
            self.sampled += 1
            self.adverse += int(d*(mid(events[s])-px) < 0)
            self.sample = None
        defer = False
        if self.order:
            defer = self._match(ts, events[self.order["symbol"]])
        elif self.plan:
            self._submit(ts)
        self.thin = False
        for b in (self.bot, self.taker):
            if b is self.bot and defer:
                # Carry only the known fee until the next fresh mark.
                b.equity = b.cash - b.pos["fee"]
                continue
            try:
                _check_exit(b, events)
            except InsufficientDepth:
                self.thin = True
                b.pending = "Datenlücke"
                continue
            b.step(ts, events, [], [])
        self._plan(ts)

    def summary(self):
        b = self.bot
        window = max(map(len, self.hist.values()))
        state = ("Datenstopp" if self.thin else "Offen" if b.pos else
                 "Limit aktiv" if self.order else "Tageslimit" if b.paused or self.taker.paused else
                 "Vorlauf" if window < WINDOW else
                 "Warten" if self.taker.pos or self.plan or (self.asof or 0) < max(b.cool,self.taker.cool)
                 else "Bereit")
        return dict(version=1, mode="paper", start=self.start, asof=self.asof, state=state,
                    window=window, equity=round(b.equity,6), net=round(b.equity-1000,6),
                    fees=round(b.fees,6), trades=b.trades, wins=b.wins, orders=self.orders,
                    filled=self.filled, partial=self.partial, expired=self.expired,
                    cancelled=self.cancelled, adverse=self.adverse, sampled=self.sampled,
                    takerNet=round(self.taker.equity-1000,6), takerTrades=self.taker.trades,
                    order={k:self.order[k] for k in ("symbol","side","price","qty","until")} if self.order else None,
                    position={k:b.pos[k] for k in ("symbol","side","entry","qty","ts")} if b.pos else None)

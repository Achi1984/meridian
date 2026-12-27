"""Offline-only veto scenarios. One USD XAUUSD demo account, long, 1 oz/tick.
No adapter or authorization. All money in integer cents. No clock or external IO.
"""
from datetime import datetime, timezone


def natural(v, positive=False):
    if type(v) is not int or v < int(positive):
        raise ValueError("invalid integer")
    return v


def instant(s):
    if type(s) is not str or len(s) != 20 or not s.endswith("Z"):
        raise ValueError("require UTC seconds")
    d = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if d.year != 2026:
        raise ValueError("fixture year")
    return int(d.timestamp())


class Scenario:
    """One serialized synthetic session. Restart only via complete replay."""

    def __init__(self):
        self.seen = set()
        self.requests = set()
        self.pending = {}
        self.position = 0
        self.last = 0
        self.day_start = None
        self.peak = 0
        self.halt = None

    def step(self, e):
        try:
            verdict = self._event(e)
        except (ValueError, KeyError, TypeError):
            self.halt = "inconsistent"
            verdict = "invalid"
        return dict(verdict=verdict, halt=self.halt, held=self.position,
                    add=sum(n for side,n,_ in self.pending.values() if side=="add"),
                    reduce=sum(n for side,n,_ in self.pending.values() if side=="reduce"))

    def _event(self, e):
        if self.halt == "inconsistent":
            return "invalid"
        if e["scope"] != "demo/Aurum/XAUUSD/USD/1oz":
            raise ValueError("scope")
        now = instant(e["time"])
        uid, key = e["event"], e["id"]
        if any(type(x) is not str or not x.strip() for x in (uid,key)):
            raise ValueError("identifier")
        if now < self.last or uid in self.seen:
            raise ValueError("event order")
        if self.last and self.last // 86400 != now // 86400:
            raise ValueError("single-day scenario")
        self.last = now
        self.seen.add(uid)
        action = e["action"]
        if action in ("timeout","kill","stop_missed"):
            self.halt = self.halt or action
            return self.halt
        if action in ("cancel_confirmed","fill"):
            side, left, limit = self.pending[key]
            if action == "fill":
                size = natural(e["ticks"], True)
                if size > left:
                    raise ValueError("overfill")
                self.position += size if side=="add" else -size
                left -= size
                if left:
                    self.pending[key] = (side,left,limit)
                    return "partial"
            del self.pending[key]
            return action
        if action not in ("add","reduce"):
            raise ValueError("action")
        duplicate = key in self.requests
        if duplicate and action == "reduce":
            return "duplicate"
        self.requests.add(key)
        size = natural(e["ticks"], True)
        if action == "reduce":
            reserved = sum(n for side,n,_ in self.pending.values() if side=="reduce")
            if e["broker_reduce_only"] is not True or size > self.position-reserved:
                return "unsafe_reduction"
            self.pending[key] = ("reduce",size,0)
            return "reduce_only"
        if self.halt:
            return "halt"
        x = e["snapshot"]
        if x["reconciled"] is not True or instant(x["asof"]) != now:
            self.halt = "unreconciled"
            return self.halt
        quote_time = instant(x["quote_time"])
        if quote_time // 86400 != now // 86400 or not 0 <= now-quote_time < 60:
            self.halt = "stale"
            return self.halt
        balance = natural(x["balance"], True)
        equity = natural(x["equity"])
        peak = natural(x["peak"], True)
        day = natural(x["day_start"], True)
        if self.day_start is not None and day != self.day_start:
            raise ValueError("day start changed")
        self.day_start = day
        if peak < max(equity,day,self.peak):
            raise ValueError("peak")
        self.peak = peak
        if equity*100 <= peak*85 or equity*100 <= day*97:
            self.halt = "loss"
            return self.halt
        if duplicate:
            return "duplicate"
        price = natural(x["max_price"],True)
        mark = natural(x["mark"],True)
        stop = natural(e["stop"],True)
        if not stop < mark <= price:
            return "price_or_stop"
        limits = x["other_caps"]
        if type(limits) is not list:
            raise ValueError("limits")
        cap = min(4_000_000, balance*2//5, *(natural(v) for v in limits))
        gross = (self.position+size)*price
        gross += sum(max(price,bound)*n for side,n,bound in self.pending.values()
                     if side=="add")
        if gross > cap:
            return "aurum_limit"
        if gross+natural(x["outside_gross"]) > natural(x["gross_cap"]):
            return "gross"
        # Stress loss for all existing and reserved XAU exposure defaults to
        # full nominal. No reduction for unconfirmed stops or pending exits.
        if (gross+natural(x["outside_group_stress"]) > natural(x["group_cap"])):
            return "group"
        if (price-stop+natural(x["friction"]))*size*200 > equity:
            return "stop_budget"
        self.pending[key] = ("add",size,price)
        return "reserve"

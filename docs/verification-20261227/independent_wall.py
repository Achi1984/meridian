"""Codex QA, separate oracle on synthetic 2026 journals, no broker interfaces."""
import copy
from datetime import datetime
import hashlib
import json
from fractions import Fraction


def event(action, ref, ticks=1, **overrides):
    at = "2026-03-03T05:30:00Z"
    result = dict(scope="demo/Aurum/XAUUSD/USD/1oz", id=ref, time=at,
                  action=action, ticks=ticks)
    if action == "add":
        result["stop"] = overrides.pop("stop", 399_000)
        result["snapshot"] = dict(balance=10_000_000, day_start=10_000_000,
            equity=10_000_000, peak=10_000_000, asof=at, quote_time=at,
            mark=400_000, max_price=400_000, friction=0, other_caps=[],
            reconciled=True, gross_cap=6_000_000, outside_gross=0,
            group_cap=5_000_000, outside_group_stress=0) | overrides
    if action == "reduce":
        result["broker_reduce_only"] = True
    return result


def scenarios():
    def buy(ref, n=1, **kw):
        return event("add", ref, n, **kw)
    def fill(ref, n):
        return event("fill", ref, n)
    def sell(ref, n):
        return event("reduce", ref, n)
    yield [buy("a",10),fill("a",4),sell("b",3),buy("c"),sell("d",2),
           fill("b",1),buy("e"),event("cancel_confirmed","a"),buy("f",6),
           fill("b",2),fill("f",6),sell("g",9)]
    yield [buy("a",5,max_price=401_000),buy("b",5),buy("c",4)]
    for fault in ("kill","timeout","stop_missed"):
        yield [buy("a",4),event(fault,"a"),fill("a",2),buy("b"),sell("c",2),fill("c",2)]
    yield [buy("a",5),buy("a"),buy("a",equity=8_500_000),buy("b")]
    yield [buy("a"),buy("b",day_start=9_900_000),buy("c")]
    yield [buy("a",2),fill("a",3),buy("b")]
    yield [buy("a",10,stop=395_000),fill("a",10)]
    for case in (dict(quote_time="2026-03-03T05:29:00Z"),
                 dict(quote_time="2026-03-03T05:29:01Z"),
                 dict(quote_time="2026-03-03T05:30:01Z"),
                 dict(asof="2026-03-03T06:30:00+01:00"),
                 dict(reconciled=False),dict(equity=9_700_000),
                 dict(equity=9_700_001),dict(peak=12_000_000),
                 dict(friction=1,stop=395_000),dict(balance=9_999_999),
                 dict(other_caps=[7_000_000,3_999_999]),dict(outside_gross=2_000_001),
                 dict(outside_group_stress=1_000_001),dict(stop=400_000)):
        yield [buy("a",10,**case),buy("b",peak=case.get("peak",10_000_000))]


def oracle(events):
    # Reference storage uses a per-ounce ledger and signed execution history.
    pending, acquired, attempted = {}, [], set()
    lock = start = None
    trace = []
    def evaluate(e):
        nonlocal lock, start
        op, key, n = e["action"], e["id"], e["ticks"]
        if lock == "inconsistent":
            return "invalid"
        if op in ("kill","timeout","stop_missed"):
            lock = op
            return lock
        if op == "cancel_confirmed":
            del pending[key]
            return op
        if op == "fill":
            if len(pending[key]) < n:
                lock = "inconsistent"
                return "invalid"
            for _ in range(n):
                acquired.append(1 if pending[key].pop() > 0 else -1)
            if pending[key]:
                return "partial"
            del pending[key]
            return "fill"
        units = [v for group in pending.values() for v in group]
        duplicate = key in attempted
        attempted.add(key)
        if op == "reduce":
            if sum(acquired)-units.count(-1) < n:
                return "unsafe_reduction"
            pending[key] = [-1]*n
            return "reduce_only"
        if lock:
            return "halt"
        x = e["snapshot"]
        if not x["asof"].endswith("Z") or start not in (None,x["day_start"]):
            lock = "inconsistent"
            return "invalid"
        if not x["reconciled"]:
            lock = "unreconciled"
            return lock
        elapsed = datetime.fromisoformat(e["time"])-datetime.fromisoformat(x["quote_time"])
        if not 0 <= elapsed.total_seconds() < 60:
            lock = "stale"
            return lock
        start = x["day_start"]
        if min(Fraction(x["equity"],start)-Fraction(97,100),
               Fraction(x["equity"],x["peak"])-Fraction(85,100)) <= 0:
            lock = "loss"
            return lock
        if duplicate:
            return "duplicate"
        price = x["max_price"]
        if x["mark"] <= e["stop"]:
            return "price_or_stop"
        ounces = [max(price,a) for a in units if a>0] + [price]*(n+sum(acquired))
        value = sum(ounces)
        if any(value>lim for lim in [4_000_000,Fraction(2,5)*x["balance"]]+x["other_caps"]):
            return "aurum_limit"
        if x["gross_cap"]-x["outside_gross"] < value:
            return "gross"
        if x["group_cap"]-x["outside_group_stress"] < value:
            return "group"
        if Fraction(x["equity"],200*n) < price-e["stop"]+x["friction"]:
            return "stop_budget"
        pending[key] = [price]*n
        return "reserve"
    for e in events:
        result = evaluate(e)
        legs = [t for order in pending.values() for t in order]
        trace.append(dict(verdict=result,halt=lock,held=sum(acquired),
                          add=sum(t>0 for t in legs),reduce=legs.count(-1)))
    return trace


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def check():
    journals = [[e | dict(event=str(i)) for i,e in enumerate(case)] for case in scenarios()]
    expected = [oracle(case) for case in journals]
    print("raw",digest(journals),"oracle",digest(expected))
    from wall import Scenario
    failures = []
    for i,case in enumerate(journals):
        runner = Scenario()
        for j,e in enumerate(case):
            got = runner.step(copy.deepcopy(e))
            if got != expected[i][j]:
                failures.append((i,j,expected[i][j],got))
    print(len(journals),"journals",sum(map(len,journals)),"events",len(failures),"differences")
    if failures:
        raise ValueError(failures)


if __name__ == "__main__":
    check()

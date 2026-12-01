"""Reconcile modeled closed pairs against same-venue realized funding evidence."""
import argparse
from decimal import Decimal
from functools import lru_cache
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

D = Decimal
MINUTE = 60000


def number(value):
    result = D(str(value))
    if not result.is_finite():
        raise ValueError("nonfinite funding input")
    return result


class EvidenceUnavailable(Exception):
    """External API did not return usable evidence for this instrument."""


class Venue:
    def __init__(self, symbol, kind, host, simulated):
        self.symbol = symbol
        self.kind = kind
        self.host = host
        self.simulated = simulated
        self.rates = {}

    def read(self, path, **params):
        query = urlencode(dict(instId=self.symbol, **params))
        headers = {"User-Agent": "Meridian-paper/1"}
        if self.simulated:
            headers["x-simulated-trading"] = "1"
        request = Request(f"https://{self.host}/api/v5/{path}?{query}", headers=headers)
        try:
            with urlopen(request, timeout=15) as response:
                payload = json.load(response)
            if payload["code"] != "0" or not isinstance(payload["data"], list):
                raise EvidenceUnavailable("unsuccessful venue response")
            return payload["data"]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise EvidenceUnavailable("unavailable venue response") from error

    def load(self, first):
        # Read consecutive, unfiltered pages down to a settlement before admission.
        after = {}
        for _ in range(10):
            page = self.read("public/funding-rate-history", limit=400, **after)
            if not page:
                break
            for row in page:
                if row["instId"] != self.symbol or row["instType"] != self.kind:
                    raise ValueError("funding instrument mismatch")
                ts, rate = int(row["fundingTime"]), number(row["realizedRate"])
                if ts in self.rates:
                    raise ValueError("duplicate funding settlement")
                self.rates[ts] = rate
            oldest = min(int(r["fundingTime"]) for r in page)
            if oldest < first or len(page) < 400:
                return
            after = {"after": oldest}
        if after and self.rates and min(self.rates) >= first:
            raise ValueError("incomplete funding pagination")

    @lru_cache(maxsize=256)
    def marks(self, stamp):
        # A confirmed mark-price minute bounds the charge while the venue
        # assesses funding. Its open alone is not the assessment price.
        if stamp % MINUTE:
            return None
        rows = self.read("market/history-mark-price-candles", bar="1m",
                         after=stamp + MINUTE, limit=2)
        match = [r for r in rows if int(r[0]) == stamp and r[-1] == "1"]
        if len(match) != 1:
            return None
        _, op, hi, lo, cl, *_ = match[0]
        low, high = number(lo), number(hi)
        if not 0 < low <= min(number(op), number(cl)) <= max(number(op), number(cl)) <= high:
            raise ValueError("invalid assessment minute mark range")
        return low, high


def funding(venue, entry, exit_at, side, quantity, ownership=None):
    """Return possible signed credits, plus the events used, or no coverage."""
    if not 0 < entry < exit_at or side not in (-1, 1) or quantity <= 0:
        raise ValueError("invalid position")
    first_possible, last_certain = ownership or (entry, exit_at)
    if not 0 < first_possible <= entry < last_certain <= exit_at:
        raise ValueError("invalid quote receipt ordering")
    rates = venue.rates
    if not rates or min(rates) > first_possible - MINUTE or max(rates) <= exit_at:
        return None
    stamps = sorted(rates)
    if any(b-a > 8*3600000 for a,b in zip(stamps,stamps[1:])
           if a <= exit_at and b >= first_possible-MINUTE):
        return None  # unresolved feed gap or unexpected venue cadence
    low = high = D(0)
    events = []
    for stamp, rate in sorted(rates.items()):
        if stamp > exit_at or stamp + MINUTE < first_possible:
            continue
        if not rate:
            events.append(dict(time=stamp, rate="0"))
            continue
        try:
            bounds = venue.marks(stamp)
        except (ArithmeticError, KeyError, ValueError, TypeError, IndexError) as error:
            raise EvidenceUnavailable("invalid assessment minute mark") from error
        if bounds is None:
            return None
        credits = [-side * quantity * mark * rate for mark in bounds]
        if stamp <= entry or stamp + MINUTE >= last_certain:
            credits.append(D(0))  # might open/close during actual assessment
        low += min(credits)
        high += max(credits)
        events.append(dict(time=stamp, realizedRate=str(rate),
                           markRange=list(map(str, bounds))))
    return low, high, events


def net_range(venue, row):
    if row is None:  # rule-skipped arm holds cash throughout this pair
        return dict(low="0", high="0", fundingEvents=[])
    side, qty, opened, closed, base, *ownership = row
    try:
        result = funding(venue, opened, closed, side, qty, ownership[0] if ownership else None)
    except EvidenceUnavailable:
        return None
    if result is None:
        return None
    low, high, events = result
    return dict(low=str(base+low), high=str(base+high), fundingEvents=events)


def fib_pairs(report):
    size = number(report["rules"]["sizeBTC"])
    for c in report["candidates"]:
        a, b = c["immediate"], c["confirmed"]
        if a["state"] != "closed" or b["state"] not in ("skipped", "closed"):
            continue
        side = {"buy": 1, "sell": -1}[c["side"]]
        def arm(x):
            if x["state"] == "closed":
                return (side, size, x["entryQuote"]["received"], x["exitQuote"]["received"],
                        number(x["netUSD"]), (x["entryQuote"]["at"],x["exitQuote"]["at"]))
        yield c["signalClose"], arm(a), arm(b)


def macd_pairs(state, rules, multiplier):
    fee = number(rules["feePerSide"])
    impact = number(rules["adverseImpactPerSide"]) * multiplier
    for event in state["intervals"]:
        entry, exit_quote = event["entry"], event["exit"]
        if not entry or not exit_quote:
            continue
        side = event["side"]
        first = number(entry["ask" if side == 1 else "bid"]) * (1 + side*impact)
        last = number(exit_quote["bid" if side == 1 else "ask"]) * (1 - side*impact)
        qty = number(rules["exposureUSDT"]) / first
        pnl = qty * (side*(last-first)-fee*(last+first))
        row = (side, qty, entry["observedAt"], exit_quote["observedAt"], pnl)
        yield event["signalClose"], row, row if event["accepted"] else None


def paired(rows, venue):
    values = []
    totals = [[D(0), D(0)], [D(0), D(0)]]
    covered = 0
    for signal, a, b in rows:
        lhs = net_range(venue, a)
        rhs = lhs if a == b else net_range(venue, b)
        values.append(dict(signalClose=signal, control=lhs, challenger=rhs,
                           coverage="bounded" if lhs is not None and rhs is not None else "missing_settlement_or_mark_evidence"))
        if lhs is not None and rhs is not None:
            covered += 1
            for i, item in enumerate((lhs, rhs)):
                totals[i][0] += number(item["low"])
                totals[i][1] += number(item["high"])
    return dict(modeledClosedPairs=len(values), fundingCoveredPairs=covered, pairs=values,
                controlNetRange=list(map(str,totals[0])) if covered and covered == len(values) else None,
                challengerNetRange=list(map(str,totals[1])) if covered and covered == len(values) else None)


def run(directory):
    def load(name):
        return json.loads((directory / (name+".json")).read_text())
    fib = load("fib-confirmation-forward")
    macd, rules = load("btc-macd-trend-state"), load("btc-macd-trend-paper")
    if (fib["study"] != "fib-confirmation-15m-v1" or fib["instrument"] != "BTC-USD_UM_XPERP-310328" or fib["currency"] != "USD" or
        macd["study"] != "btc-macd-4h-trend-v1" or rules["study"] != macd["study"] or
        any(macd[k] != rules[k] for k in ("asOf","start","end","completedIntervals"))):
        raise ValueError("unexpected study or inconsistent published sources")
    records = {}
    for key, venue, start, arms in (
        ("fib", Venue(fib["instrument"], "FUTURES", "eea.okx.com", True), fib["start"],
         {"observedBook":list(fib_pairs(fib))}),
        ("macd", Venue("BTC-USDT-SWAP", "SWAP", "www.okx.com", False), macd["start"],
         {"normalImpact":list(macd_pairs(macd,rules,1)), "doubleImpact":list(macd_pairs(macd,rules,2))})):
        expected = fib["summary"]["paired"] if key == "fib" else rules["completedIntervals"]
        if any(len(rows) != expected for rows in arms.values()):
            raise ValueError("published closed-pair count mismatch")
        receipt_error = None
        if any(arms.values()):
            try:
                venue.load(start)
            except (EvidenceUnavailable, ValueError, ArithmeticError, KeyError, TypeError) as error:
                # A partially retrieved chain cannot establish any pair's coverage.
                venue.rates.clear()
                receipt_error = type(error).__name__
        records[key] = {name:paired(rows,venue) for name,rows in arms.items()}
        if receipt_error:
            records[key]["fundingHistoryUnavailable"] = receipt_error
    return dict(basis="modeled close-to-close results after funding; ranges use realized rate and confirmed assessment-minute mark extrema",
                coverage="closed matched pairs only; pending quote, unresolved signal, and open positions excluded",
                units={"fib":"USD","macd":"USDT"}, reportsAsOf={"fib":fib["asOf"],"macd":rules["asOf"]},
                studies=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.directory),indent=2))

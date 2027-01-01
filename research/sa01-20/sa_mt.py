"""SA01-05. Offline MT diagnostic only. No account or strategy writes."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


PINS = {
    "old.json": "5970492c35a12f64604e7cc8d45094d1c840bcd2b480aa06fbcf36ac14d25fda",
    "middle.json": "32200ac68df9b151f20ad9eba995c31d74e8d482d6fb958493e9bab997bc67d2",
    "now.json": "aaac3fdeb8035046fc72081940f931de377cfe22671c3be96dc98c45cf64dbb6",
}


def number(x):
    if type(x) not in (int, float) or not isfinite(x):
        raise ValueError("missing or invalid number")
    return x


def audit(snapshots):
    """First seen means earliest in the supplied archive, not original publication."""
    first, last, eligible, revisions = {}, {}, {}, []
    previous = None
    for s in snapshots:
        t = datetime.fromisoformat(s["asOf"])
        if t.utcoffset() is None or (previous and t <= previous):
            raise ValueError("unordered snapshot")
        previous = t
        today = t.astimezone(timezone.utc).date()
        if s["id"] != "MERIDIAN-MT-FORWARD" or s["mode"] != "paper":
            raise ValueError("wrong stream")
        seen = set()
        for day, nav in s["curve"]:
            d = date.fromisoformat(day)
            if day in seen or d > today or number(nav) <= 0:
                raise ValueError("invalid curve")
            seen.add(day)
            first.setdefault(day, [s["asOf"], nav])
            if day in last and last[day][1] != nav:
                old_t, old_nav = last[day]
                revisions.append(dict(day=day, before=old_t, after=s["asOf"],
                                      prior_day=d < datetime.fromisoformat(old_t).astimezone(timezone.utc).date(),
                                      delta_bp_initial=round(10000 * (nav-old_nav), 6)))
            last[day] = [s["asOf"], nav]
            # Require explicit per-market finality, including confirmed non-trading days.
            flags = s.get("finalByMarket", {}).get(day, {})
            if d < today and s["weights"] and all(flags.get(k) is True for k in s["weights"]):
                eligible.setdefault(day, [s["asOf"], nav])
    return dict(first_observed=first, revisions=revisions, verified_closes=eligible,
                prior_day_revisions=sum(r["prior_day"] for r in revisions))


def settle(*, nav, old_contract, new_contract, qty, next_qty, multiplier,
           prior_mark, old_close, new_close, fee_bps, financing_paid):
    """One linear futures sleeve. Supplied same-time executable marks, signed quantities.
    Keep qty fixed between trades. Financing is signed in account currency.
    On expiry trade both legs, without earning the difference between contracts.
    """
    for x in (nav, qty, next_qty, multiplier, prior_mark, old_close, new_close,
              fee_bps, financing_paid):
        number(x)
    if nav <= 0 or multiplier <= 0 or fee_bps < 0 or not old_contract or not new_contract:
        raise ValueError("incomplete inputs")
    pnl = qty * multiplier * (old_close - prior_mark)
    if old_contract == new_contract:
        if old_close != new_close:
            raise ValueError("inconsistent mark")
        turnover = abs((next_qty-qty)*old_close)*multiplier
    else:
        turnover = (abs(qty*old_close)+abs(next_qty*new_close))*multiplier
    fees = turnover * fee_bps / 10000
    end = number(nav + pnl - financing_paid - fees)
    if end <= 0:
        raise ValueError("insolvent")
    return dict(nav=end, gross=pnl, fees=fees, turnover=turnover,
                exposure_weight=next_qty*new_close*multiplier/end)


def example():
    kw = dict(nav=1000, old_contract="A", new_contract="A", qty=10, next_qty=10,
              multiplier=1, prior_mark=10, old_close=-5, new_close=-5,
              fee_bps=12, financing_paid=0)
    a = settle(**kw)
    b = settle(**dict(kw, nav=a["nav"], prior_mark=-5, old_close=10, new_close=10))
    roll = settle(**dict(kw, new_contract="B", old_close=10, new_close=12,
                         financing_paid=1))
    return dict(negative_price_nav=[1000, a["nav"], b["nav"]], roll=roll)


def report():
    snapshots = []
    for name, digest in PINS.items():
        raw = Path(name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        snapshots.append(json.loads(raw))
    result = audit(snapshots)
    result.update(historical_corrected_net=None,
                  missing=["per-market close confirmation", "dated contracts and quantities",
                           "roll fills", "execution costs and financing"],
                  synthetic_only=example())
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))

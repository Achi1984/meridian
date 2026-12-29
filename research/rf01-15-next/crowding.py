"""RF03 pre-2027 synthetic receipt screening; never executes or estimates PnL."""
from datetime import timedelta
from decimal import Decimal, localcontext
from receipts import inspect, utc, finite, good_text, LOCK


def screen(decision_at, *, funding, oi, market, identity, synthetic_only=False):
    blank={"verdict":"UNAVAILABLE", "direction":None, "execution_authorized":False, "actual_pnl_available":False}
    if synthetic_only is not True: return blank
    try:
        d=utc(decision_at)
        if any((d.minute,d.second,d.microsecond)) or d+timedelta(hours=25)>=LOCK: return blank
        rows=(funding,oi,market,identity)
        if tuple(r.kind for r in rows)!=("FUNDING","OI","MARKET","IDENTITY"): return blank
        f,o,m,i=map(inspect,rows)
        for r in rows:
            if not utc(r.known_at)<=d or d-utc(r.event_at)>timedelta(hours=1): return blank
        ids=tuple(i.get(k) for k in ("asset_id","venue","instrument","token_unit"))
        if not all(good_text(x) for x in ids) or ids[1] not in ("OKX","BINANCE"): return blank
        if any(tuple(p.get(k) for k in ("asset_id","venue","instrument","token_unit"))!=ids for p in (f,o,m)): return blank
        if i.get("status")!="TRADING" or i.get("instrument_type")!="LINEAR_PERP" or i.get("quote")!="USDT" or m.get("quote")!="USDT": return blank
        listed=utc(i["listed_at"],contextual=True)
        if listed>utc(identity.event_at) or (i.get("delisting_at") is not None and utc(i["delisting_at"])<=d+timedelta(hours=25)): return blank
        # Actual realized interval, not a future predicted funding rate. Current snapshot
        # must attest the schedule as known now, including no intervening settlement.
        if f.get("rate_unit")!="FRACTION" or f.get("actual_settlement") is not True or f.get("latest_confirmed") is not True or f.get("schedule_complete") is not True: return blank
        prev,end,nxt=map(utc,(f["previous_settlement_at"],f["settlement_at"],f["next_scheduled_at"]))
        if not prev<end<=utc(funding.event_at)<=d<nxt: return blank
        seconds=(end-prev).total_seconds()
        if not finite(seconds) or seconds<=0: return blank
        a,b=utc(o["window_start"]),utc(o["window_end"])
        c,e=utc(m["window_start"]),utc(m["window_end"])
        if b!=utc(oi.event_at) or e!=utc(market.event_at) or b!=e or b-a!=timedelta(hours=24) or e-c!=timedelta(hours=4): return blank
        if listed>min(prev,a,c) or o.get("oi_unit") not in ("CONTRACT","BASE_TOKEN") or o.get("start_oi_unit")!=o["oi_unit"] or o.get("end_oi_unit")!=o["oi_unit"]: return blank
        rate,oi0,oi1,px0,px1=f["rate"],o["start_oi"],o["end_oi"],m["start_price"],m["end_price"]
        if not all(finite(v) for v in (rate,oi0,oi1,px0,px1)) or oi0<=0 or oi1<0 or px0<=0 or px1<=0: return blank
        # Cross multiplication gives the fixed 9bp/day inclusive boundary without
        # first rounding a division. Decimal from canonical numbers avoids binary drift.
        with localcontext() as ctx:
            ctx.prec=80
            daily=Decimal(str(rate))*Decimal(86400)
            boundary=Decimal("0.0009")*Decimal(str(seconds))
            direction="FLAT"
            if oi1>oi0:
                if daily>=boundary and px1<px0: direction="SHORT"
                elif daily<=-boundary and px1>px0: direction="LONG"
            normalized=float(daily/Decimal(str(seconds)))
        if not finite(normalized): return blank
        return {**blank,"verdict":"PASS" if direction!="FLAT" else "KILL", "direction":direction,
                "daily_equivalent_observed_rate":normalized,"receipt_sha256":[r.receipt_sha256 for r in rows]}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ArithmeticError):
        return blank

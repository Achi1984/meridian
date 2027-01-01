"""RF01–RF15: isolated, offline research primitives; no execution or data acquisition."""
from datetime import datetime, timedelta, timezone
from math import isfinite, sqrt
from statistics import mean

START = datetime(2021, 1, 1, tzinfo=timezone.utc)
LOCK = datetime(2027, 1, 1, tzinfo=timezone.utc)
PASS, WARN, KILL, UNAVAILABLE = "PASS", "WARN", "KILL", "UNAVAILABLE"

def number(x):
    try:
        return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x)
    except (OverflowError, TypeError):
        return False

def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("UTC timestamp required")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None or t.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamp required")
    if not START <= t < LOCK:
        raise ValueError("research date outside 2021–2026")
    return t

def observed(row, decision, max_age_hours):
    """Point-in-time receipt: separate event time and publicly known/ingested time."""
    try:
        if not number(max_age_hours) or max_age_hours < 0:
            return False
        d = timestamp(decision)
        event = timestamp(row["event_at"])
        known = timestamp(row["known_at"])
        return (event <= known <= d and d-event <= timedelta(hours=max_age_hours)
                and isinstance(row["source"], str) and bool(row["source"].strip()))
    except (TypeError, KeyError, ValueError, OverflowError):
        return False

def field(row, key):
    value = row.get(key) if isinstance(row, dict) else None
    if not number(value):
        raise ValueError(f"missing/nonfinite {key}")
    return value

def unlock_fraction(row, decision):
    """RF01: announced future release divided by then circulating supply, not FDV forecast."""
    if not observed(row, decision, 24):
        return None
    try:
        d, release = timestamp(decision), timestamp(row["release_at"])
        if timestamp(row["announced_at"]) > timestamp(row["known_at"]):
            return None
        fraction = field(row, "unlock_tokens") / field(row, "circulating_tokens")
        if not number(fraction) or fraction <= 0 or field(row, "circulating_tokens") <= 0:
            return None
        return fraction if d < release <= d + timedelta(days=7) else 0.0
    except (ValueError, KeyError, TypeError, ZeroDivisionError, OverflowError):
        return None

def relative_weakness(coin, btc, eth, peers):
    """Peer basket must exclude target, include historically eligible delisted assets."""
    if not all(number(v) and v >= -1 for v in (coin, btc, eth, peers)):
        return None
    return max(coin-btc, coin-eth, coin-peers)

def unlock_weakness(unlock, weakness, funding_rate, oi_change, market_return):
    """RF02 research hypothesis only; positive funding supports shorts, not a guarantee."""
    if not all(number(v) for v in (unlock, weakness, funding_rate, oi_change, market_return)):
        return UNAVAILABLE
    return PASS if unlock >= .05 and weakness <= -.02 and funding_rate > 0 and oi_change > 0 and market_return >= 0 else KILL

def funding_reversal(funding_daily, oi_change, momentum):
    """RF03: standardized daily-equivalent *observed* funding; crowding + fade."""
    if not all(number(v) for v in (funding_daily, oi_change, momentum)):
        return UNAVAILABLE
    if oi_change <= 0:
        return "FLAT"
    if funding_daily >= .0009 and momentum < 0:
        return "SHORT"
    if funding_daily <= -.0009 and momentum > 0:
        return "LONG"
    return "FLAT"

def funding_cashflow(side, notional, rate):
    """Actual settlement mark notional, fractional rate. Signed receipt."""
    if side not in ("LONG", "SHORT") or not number(notional) or notional < 0 or not number(rate):
        raise ValueError("invalid settlement")
    cash = notional * rate * (-1 if side == "LONG" else 1)
    if not number(cash):
        raise ValueError("nonfinite cashflow")
    return cash

def settled_funding(side, events, entry, exit_at, expected_settlements):
    """RF04 accounting. No constant 8h assumption: signed, deduplicated settlement cashflows.
    Entry/exit equality is deliberately ambiguous and rejected pending venue fill ordering.
    expected_settlements must come from a separately verified venue schedule receipt.
    """
    if side not in ("LONG", "SHORT"): raise ValueError("invalid side")
    a,b = timestamp(entry), timestamp(exit_at)
    if a >= b:
        raise ValueError("invalid holding interval")
    expected=[timestamp(t) for t in expected_settlements]
    if len(set(expected))!=len(expected) or any(not a<t<b for t in expected):
        raise ValueError("invalid expected settlement schedule")
    seen=set()
    total=0.
    for e in events:
        t=timestamp(e["settlement_at"])
        known=timestamp(e["known_at"])
        if t in seen or t in (a,b) or known < t or known > b or not a < t < b:
            raise ValueError("ambiguous, duplicate or out-of-period settlement")
        seen.add(t)
        total += funding_cashflow(side,e["notional"],e["rate"])
    if seen!=set(expected): raise ValueError("missing or unexpected settlement")
    if not number(total): raise ValueError("nonfinite total")
    return total

def spot_perp_pnl(spot_entry, spot_exit, perp_entry, perp_exit, qty, funding, costs):
    """RF04 dollar ledger for equal base-unit quantities, long spot/short linear perp."""
    v=(spot_entry,spot_exit,perp_entry,perp_exit,qty,funding,costs)
    if not all(number(x) for x in v) or min(v[:4])<=0 or qty<=0 or costs<0:
        raise ValueError("invalid matched legs")
    net=qty*((spot_exit-spot_entry)+(perp_entry-perp_exit))+funding-costs
    if not number(net): raise ValueError("nonfinite net")
    return net

def float_ratio(market_cap, fdv):
    if not all(number(v) for v in (market_cap,fdv)) or not 0 < market_cap <= fdv:
        return None
    return market_cap/fdv

def low_float_candidate(ratio, unlock, weakness):
    """RF05 incremental unlock/float hypothesis; no mechanically predicted price."""
    if not all(number(x) for x in (ratio,unlock,weakness)) or not 0<ratio<=1 or unlock<0:
        return UNAVAILABLE
    return PASS if ratio<=.2 and unlock>=.05 and weakness<=-.02 else KILL

def liquidation_distance(mark, liq, side):
    """RF06 actual exchange-provided mark and liquidation price, no leverage approximation."""
    if side not in ("LONG","SHORT") or not all(number(x) and x>0 for x in (mark,liq)):
        return None
    return (mark-liq)/mark if side=="LONG" else (liq-mark)/mark

def cascade_indicator(liquidated_usd, observed_volume, oi_change):
    if not all(number(x) for x in (liquidated_usd,observed_volume,oi_change)) or not 0<=liquidated_usd<=observed_volume or observed_volume<=0:
        return UNAVAILABLE
    return WARN if liquidated_usd/observed_volume >= .05 and oi_change<0 else PASS

def size_cap(equity, risk_fraction, stop_distance, free_cash, cost_fraction):
    """RF07 unlevered exposure cap; not a fill or a broker order."""
    vals=(equity,risk_fraction,stop_distance,free_cash,cost_fraction)
    if not all(number(v) for v in vals) or equity<=0 or not 0<risk_fraction<=1 or not 0<stop_distance<=1 or free_cash<0 or cost_fraction<0:
        return None
    return min(equity, free_cash/(1+cost_fraction), equity*risk_fraction/(stop_distance+cost_fraction))

def correlation(a,b):
    """RF08 signed strategy return correlations, equal aligned timestamps by caller."""
    if len(a)!=len(b) or len(a)<20 or not all(number(x) for x in [*a,*b]):
        return None
    ma,mb=mean(a),mean(b)
    x=[v-ma for v in a]; y=[v-mb for v in b]
    denom=sqrt(sum(v*v for v in x)*sum(v*v for v in y))
    if denom==0 or not number(denom): return None
    v=sum(p*q for p,q in zip(x,y))/denom
    return max(-1.,min(1.,v)) if number(v) else None

def hedge_beta(asset, benchmark):
    """RF09 descriptive single-factor hedge ratio, not a market instruction."""
    if correlation(asset,benchmark) is None: return None
    m1,m2=mean(asset),mean(benchmark)
    v=sum((y-m2)**2 for y in benchmark)
    if v==0:return None
    beta=sum((x-m1)*(y-m2) for x,y in zip(asset,benchmark))/v
    return beta if number(beta) else None

def funding_horizon(expected_signed_funding, expected_price_edge, exit_cost):
    """RF10 expected quantities in USDT, known by decision instant."""
    if not all(number(v) for v in (expected_signed_funding,expected_price_edge,exit_cost)) or exit_cost<0:
        return UNAVAILABLE
    net=expected_price_edge+expected_signed_funding-exit_cost
    if not number(net): return UNAVAILABLE
    return PASS if net>0 else KILL

def walk_book(levels, quantity, side):
    """RF11 consume actual ordered ask/bid price,base-size levels; no constant-pool approximation."""
    if side not in ("BUY","SELL") or not number(quantity) or quantity<=0 or not levels:return None
    previous=None; remaining=quantity; total=0.
    for price,qty in levels:
        if not all(number(v) and v>0 for v in (price,qty)):return None
        if previous is not None and ((side=="BUY" and price<previous) or (side=="SELL" and price>previous)):return None
        previous=price
        take=min(remaining,qty); total+=price*take; remaining-=take
    if remaining>0:return None
    vwap=total/quantity; best=levels[0][0]
    slippage=(vwap-best)/best if side=="BUY" else (best-vwap)/best
    return (vwap,slippage) if number(vwap) and number(slippage) else None

def break_even(gain,loss,cost):
    """RF12 p=(loss+cost)/(gain+loss), all positive units except cost may be zero."""
    if not all(number(x) for x in (gain,loss,cost)) or gain<=0 or loss<=0 or cost<0:
        return None
    scale=max(gain,loss,cost)
    denom=gain/scale+loss/scale
    if denom==0: return None
    p=(loss/scale+cost/scale)/denom
    return p if number(p) else None  # >=1 means no attainable positive net edge

def expected_net(p,gain,loss,cost):
    if not number(p) or not 0<=p<=1 or break_even(gain,loss,cost) is None:
        return None
    net=p*gain-(1-p)*loss-cost
    return net if number(net) else None

def drawdown_multiplier(equity,peak):
    """RF13 pre-fixed conservative research schedule, not fitted to PnL."""
    if not all(number(v) and v>0 for v in (equity,peak)) or equity>peak:return None
    return .25 if equity<=peak*.8 else .5 if equity<=peak*.9 else .75 if equity<=peak*.95 else 1.

def budget_remaining(equity,risk_fraction,open_risks,candidate_risk):
    """RF14 conservative no-diversification-credit sum of stressed losses."""
    if not all(number(x) for x in [equity,risk_fraction,candidate_risk,*open_risks]) or equity<=0 or not 0<risk_fraction<=1 or candidate_risk<0 or any(x<0 for x in open_risks):
        return None
    left=equity*risk_fraction-sum(open_risks)-candidate_risk
    return left if number(left) else None

REQUIRED=("data","net_edge","funding","liquidity","slippage","liquidation","unlock","regime","correlation","risk_budget")
def validate(checks):
    """RF15 strict gate: explicit values only; WARN/unknown never authorize a research candidate."""
    if not isinstance(checks,dict) or set(checks)-set(REQUIRED):
        raise ValueError("unrecognized check")
    normalized={k:checks.get(k,UNAVAILABLE) for k in REQUIRED}
    if any(v not in (PASS,WARN,KILL,UNAVAILABLE) for v in normalized.values()):
        raise ValueError("invalid verdict")
    result=next((v for v in (KILL,UNAVAILABLE,WARN) if v in normalized.values()),PASS)
    return {"verdict":result,"eligible_for_research":result==PASS,"execution_authorized":False,"checks":normalized}

def unlock_candidate(fraction):
    if not number(fraction) or fraction<0: return UNAVAILABLE
    return PASS if fraction>=.05 else KILL

def select_uncorrelated(candidates, max_corr=.8):
    """RF08 pre-ranked (unique id, aligned signed PnL returns) list; unknown is exclusion.
    No allocation or optimization. Caller must deduplicate identical market/direction/signals.
    """
    if not number(max_corr) or not 0<=max_corr<=1: raise ValueError("invalid threshold")
    chosen=[]; seen=set(); excluded={}
    for name,returns in candidates:
        if not isinstance(name,str) or not name or name in seen:
            raise ValueError("duplicate or invalid candidate id")
        seen.add(name)
        if correlation(returns,returns) is None:
            excluded[name]=UNAVAILABLE; continue
        correlations=[correlation(returns,v) for _,v in chosen]
        if any(c is None for c in correlations):
            excluded[name]=UNAVAILABLE
        elif any(c>=max_corr for c in correlations):
            excluded[name]=KILL
        else: chosen.append((name,returns))
    return [name for name,_ in chosen],excluded

def screen_snapshot(decision, token, market):
    """RF01/02/03/05 source-gated synthetic screening; not backtest or execution.
    Market receipt must be <=1h old, token receipt <=24h old; input identity must match.
    Caller must independently establish archive provenance, vintage/corrections and
    peer basket construction. A source label alone cannot prove these.
    """
    timestamp(decision)
    out={"RF01":UNAVAILABLE,"RF02":UNAVAILABLE,"RF03":UNAVAILABLE,"RF04":"REFERENCE_ONLY","RF05":UNAVAILABLE}
    if not observed(market,decision,1):
        return out
    identity=market.get("asset_id")
    if not isinstance(identity,str) or not identity:
        return out
    try:
        out["RF03"]=funding_reversal(field(market,"funding_daily"),field(market,"oi_change_24h"),field(market,"momentum_4h"))
    except ValueError:
        pass
    if not observed(token,decision,24) or token.get("asset_id")!=identity:
        return out
    fraction=unlock_fraction(token,decision)
    out["RF01"]=unlock_candidate(fraction)
    try:
        weakness=relative_weakness(*(field(market,k) for k in ("return_24h","btc_24h","eth_24h","peers_24h")))
    except ValueError:
        weakness=None
    try:
        out["RF02"]=unlock_weakness(fraction,weakness,field(market,"funding_rate"),field(market,"oi_change_24h"),field(market,"peers_24h"))
    except ValueError:
        pass
    try:
        out["RF05"]=low_float_candidate(float_ratio(field(token,"market_cap"),field(token,"fdv")),fraction,weakness)
    except ValueError:
        pass
    return out


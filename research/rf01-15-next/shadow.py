"""RF06–RF15 shadow *diagnostic* replay, strictly synthetic/pre-2027.

Uses the original RF reference math without changing its code. No network, actual
account PnL, broker/position management or order authorization. The fixture's source
labels/hashes, completeness assertions, budgets, estimated edge and external verdicts
are *not* independently authenticated. A future real-data adapter needs separate
provenance, preregistration, calibrated probabilities and a trusted released registry.
"""
from datetime import timedelta
from pathlib import Path
import importlib.util
import re

_spec=importlib.util.spec_from_file_location("rf01_15_reference", Path(__file__).resolve().parents[1]/"rf01-15"/"rf.py")
rf=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rf)
PASS,WARN,KILL,UNAVAILABLE=rf.PASS,rf.WARN,rf.KILL,rf.UNAVAILABLE
VERDICTS=(PASS,WARN,KILL,UNAVAILABLE)
# Fixed conservative shadow hypotheses, no optimization: 10% liquidation warning;
# 0.8 correlation gate from rf.select_uncorrelated.
LIQ_WARN=.10
CORR_CAP=.8


def _text(x):
    return isinstance(x,str) and bool(x.strip()) and x==x.strip()


def _num(x):
    return rf.number(x)


def _merge(*verdicts):
    return next((v for v in (KILL,UNAVAILABLE,WARN) if v in verdicts),PASS)


def _result(verdict, **values):
    return {"verdict":verdict,**values}


def _bad(reason):
    return _result(UNAVAILABLE,reason=reason)


def _section(data,name,decision,age,asset,instrument,venue,side,portfolio,strategy,account,position):
    row=data.get(name)
    if not isinstance(row,dict) or not rf.observed(row,decision,age):
        raise ValueError(f"missing, stale or future {name} receipt")
    if not isinstance(row.get("source_sha256"),str) or not re.fullmatch(r"[0-9a-f]{64}",row["source_sha256"]):
        raise ValueError(f"missing source digest for {name}")
    if (row.get("asset_id"),row.get("instrument_id"),row.get("venue"),row.get("side"),row.get("portfolio_id"),row.get("unit")) != (asset,instrument,venue,side,portfolio,"USDT"):
        raise ValueError(f"scope/identity mismatch for {name}")
    if (row.get("strategy_id"),row.get("account_id"),row.get("candidate_position_id")) != (strategy,account,position):
        raise ValueError(f"strategy/account/candidate scope mismatch for {name}")
    return row


def _safe(fn):
    """Malformed/unbounded input is unavailable, not a pass or fabricated number."""
    try:
        return fn()
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError,AttributeError):
        return _bad("invalid or incomplete input")


def _risk_ledger(row,candidate):
    """Complete synthetic risk ledger: open, pending orders and disjoint reserves.

    IDs are account/venue scoped. A stable risk_id prevents cross-category aliasing.
    Exact duplicate economic receipts collapse; ambiguous overlaps fail closed.
    Reserved cash is separately subtracted from the candidate account cash capacity.
    Stressed losses from every category are charged once to the whole portfolio.
    """
    flags=("coverage_complete","pending_orders_complete","pending_reserves_complete")
    if not all(row.get(k) is True for k in flags):raise ValueError("unconfirmed portfolio/pending coverage")
    seen={}; risk_ids={}; counts={}; total=0
    for category,id_key in (("positions","position_id"),("pending_orders","order_id"),("pending_reserves","reserve_id")):
        if not isinstance(row.get(category),list):raise ValueError("missing risk category")
        counts[category]=0
        for p in row[category]:
            total+=1
            if not isinstance(p,dict):raise ValueError("invalid risk row")
            identity=tuple(p.get(k) for k in ("account_id","venue",id_key))
            stable=(*identity[:2],p.get("risk_id"))
            if not all(_text(v) for v in (*identity,*stable,p.get("asset_id"),p.get("instrument_id"),p.get("strategy_id"))) or p.get("side") not in ("LONG","SHORT") or p.get("unit")!="USDT" or p.get("portfolio_id")!=row["portfolio_id"]:
                raise ValueError("risk identity/scope")
            if identity==candidate or stable==candidate:raise ValueError("candidate is an existing allocation")
            risk=p.get("stressed_loss_usdt")
            cash=0. if category=="positions" else p.get("reserved_cash_usdt")
            if not all(_num(v) and v>=0 for v in (risk,cash)):raise ValueError("missing stressed loss or reserve")
            signature=(stable,p["asset_id"],p["instrument_id"],p["side"],p["strategy_id"],risk,cash)
            key=(category,*identity)
            if key in seen:
                if seen[key]!=signature:raise ValueError("conflicting duplicate risk receipt")
                continue
            if stable in risk_ids:raise ValueError("ambiguous risk overlap across native records")
            seen[key]=signature;risk_ids[stable]=key;counts[category]+=1
    losses=[v[-2] for v in seen.values()]
    cash=sum(v[-1] for v in seen.values() if v[0][:2]==candidate[:2])
    if not _num(cash):raise ValueError("invalid pending cash")
    return seen,losses,cash,counts,total-len(seen)


def _series(points,decision,receipt):
    """Require aligned, consecutive UTC daily periods and explicit per-point availability."""
    if not isinstance(points,list) or len(points)<20:
        raise ValueError("fewer than 20 daily observations")
    times=[]; returns=[]; previous=None
    d=rf.timestamp(decision); receipt_known=rf.timestamp(receipt["known_at"])
    for p in points:
        if not isinstance(p,dict):raise ValueError("invalid return row")
        t=rf.timestamp(p["period_end"]); known=rf.timestamp(p["known_at"]); ret=p["signed_return"]
        if not _num(ret) or not t<=known<=receipt_known<=d or any((t.hour,t.minute,t.second,t.microsecond)):
            raise ValueError("unexpected period/availability")
        if previous is not None and t-previous!=timedelta(days=1):raise ValueError("nonconsecutive or duplicate period")
        times.append(t);returns.append(ret);previous=t
    if times[-1]!=rf.timestamp(receipt["event_at"]) or d-times[-1]>timedelta(hours=24):
        raise ValueError("stale series")
    return times,returns


def _levels(levels,side):
    if not isinstance(levels,list) or not levels:raise ValueError("missing ordered book")
    out=[];prev=None
    for p in levels:
        if not isinstance(p,(list,tuple)) or len(p)!=2:raise ValueError("malformed level")
        price,qty=p
        if not all(_num(v) and v>0 for v in (price,qty)):raise ValueError("invalid price/size")
        if prev is not None and ((side=="BUY" and price<=prev) or (side=="SELL" and price>=prev)):
            raise ValueError("unordered or duplicate price levels")
        prev=price;out.append((price,qty))
    return out


def replay(snapshot):
    """Return RF06–RF15 diagnostics for a synthetic, pre-cutover decision snapshot.

    Required inputs: identity, decision_at, synthetic_only=True, source envelopes for
    liquidation/sizing/returns/funding/order_book/edge/drawdown/portfolio/unlock/regime.
    Envelopes include scoped identity/unit, event_at/known_at/source/source_sha256.
    Freshness uses reference 1h market age, 24h daily series and fixed conservative 1min depth;
    tighter production limits and exchange position/settlement ordering are not inferred.
    The exchange-style liquidation snapshot models a hypothetical candidate only: no
    actual exchange pretrade position or new liquidation estimate is asserted.
    A separate conservative 25h cutover guard respects the reference next-hour
    simulated fill +24h hold, even for this decision-relative economics diagnostic.
    RF11 accepts the fixture's preregistered nonnegative total mid-relative cost
    tolerance (not fitted). Forecasts share a precise 24h decision-relative horizon
    entirely before 2027, same quantity and mid-to-mid gross price basis: not a fill
    schedule. Entry spread and depth, and explicit estimated exit total cost, each
    appear once. Pending order/reserve coverage must be explicitly complete and
    disjoint; their synthetic stressed loss and candidate-account reserved cash are
    charged in separate budget dimensions.
    RF13 existing drawdown rule is diagnostic and a conservative size multiplier.
    RF10 and RF12 reuse the same funding estimate (no extra funding charge). RF07,
    RF13, and RF14 reuse one conservative stressed candidate loss; no risk-budget
    credit is created by multiple gate passes. RF09 supplies no hedge or diversification
    credit. RF14 identical
    duplicate open-position identity (account, venue, position) collapses only if
    immutable economic signature matches; distinct positions always retain stressed loss.
    """
    parts={f"RF{i:02d}":_bad("not evaluated") for i in range(6,15)}
    checks={k:UNAVAILABLE for k in rf.REQUIRED}
    def finish():
        parts["RF15"]=rf.validate(checks)
        return {"synthetic_only":True,"actual_pnl_available":False,"execution_authorized":False,**parts}
    if not isinstance(snapshot,dict) or snapshot.get("synthetic_only") is not True:return finish()
    try:
        decision=snapshot["decision_at"]; instant=rf.timestamp(decision)
        if instant+timedelta(hours=25)>=rf.LOCK:return finish()
        asset,instrument,venue,side,portfolio,strategy,account,position=(snapshot[k] for k in ("asset_id","instrument_id","venue","side","portfolio_id","strategy_id","account_id","candidate_position_id"))
        if not all(_text(x) for x in (asset,instrument,venue,portfolio,strategy,account,position)) or side not in ("LONG","SHORT"):return finish()
    except (ValueError,TypeError,KeyError,OverflowError):return finish()
    sections={}
    for name in ("liquidation","sizing","returns","funding","order_book","edge","drawdown","portfolio","unlock","regime"):
        age=24 if name in ("returns","unlock","regime") else 1/60 if name=="order_book" else 1
        try:sections[name]=_section(snapshot,name,decision,age,asset,instrument,venue,side,portfolio,strategy,account,position)
        except (ValueError,TypeError,KeyError,OverflowError):pass
    def run_liq():
        row=sections["liquidation"]
        if row.get("exchange_reported") is not True or row.get("observed_position_id")!=position:
            return _bad("synthetic hypothetical liquidation receipt unavailable")
        distance=rf.liquidation_distance(row["mark"],row["liquidation_price"],side)
        cascade=rf.cascade_indicator(row["liquidated_usdt"],row["observed_volume_usdt"],row["oi_change"])
        if not _num(distance):return _bad("invalid liquidation distance")
        level=KILL if distance<=0 else WARN if distance<LIQ_WARN else PASS
        return _result(_merge(level,cascade),distance_fraction=distance,cascade=cascade,synthetic_hypothetical_candidate=True,actual_exchange_receipt=False)
    parts["RF06"]=_safe(run_liq)
    checks["liquidation"]=parts["RF06"]["verdict"]
    # Walk the normalized opposite-side depth, charging spread from the paired mid.
    # No partial or actual fill claim.
    def run_book():
        row=sections["order_book"]; order_side="BUY" if side=="LONG" else "SELL"
        if row.get("depth_side")!=order_side or row.get("depth_complete") is not True:raise ValueError("unknown depth")
        levels=_levels(row["levels"],order_side); qty=row["candidate_quantity"]
        max_slip=row["max_slippage_fraction"]
        if not _num(qty) or qty<=0 or not _num(max_slip) or not 0<=max_slip<=1:raise ValueError("bad depth parameters")
        bid,ask=row["best_bid"],row["best_ask"]
        if not all(_num(v) and v>0 for v in (bid,ask)) or bid>ask or levels[0][0]!=(ask if order_side=="BUY" else bid):
            raise ValueError("crossed, unknown or mismatched top of same book")
        mid=bid+(ask-bid)/2
        if not _num(mid) or mid<=0:raise ValueError("invalid mid")
        walk=rf.walk_book(levels,qty,order_side)
        if walk is None:
            available=sum(q for _,q in levels)
            if _num(available) and available<qty:return _result(KILL,liquidity=KILL,slippage=UNAVAILABLE,reason="confirmed insufficient displayed depth")
            return _bad("numeric depth ambiguity")
        px,depth_slip=walk; notional=qty*px
        depth_cost=abs(px-levels[0][0])*qty;spread_cost=abs(levels[0][0]-mid)*qty
        total_cost=depth_cost+spread_cost;slip=abs(px-mid)/mid
        if not all(_num(v) for v in (notional,depth_cost,spread_cost,total_cost,slip,depth_slip)) or notional<=0 or min(slip,depth_slip)<0:raise ValueError("invalid modeled book cost")
        sv=PASS if slip<=max_slip else KILL
        return _result(sv,liquidity=PASS,slippage=sv,modeled_vwap=px,modeled_notional_usdt=notional,modeled_quantity=qty,reference_mid=mid,entry_depth_slippage_usdt=depth_cost,entry_spread_usdt=spread_cost,entry_spread_and_slippage_usdt=total_cost,slippage_fraction=slip,depth_slippage_fraction=depth_slip)
    parts["RF11"]=_safe(run_book)
    checks["liquidity"]=parts["RF11"].get("liquidity",UNAVAILABLE)
    checks["slippage"]=parts["RF11"].get("slippage",UNAVAILABLE)
    # Costs are explicit, in one USDT accounting scope, with adverse funding doubled
    # but favorable funding unchanged. Never add depth cost twice.
    def economics():
        book=parts["RF11"];edge=sections["edge"];funding=sections["funding"]
        if not all(_num(row.get("holding_horizon_hours")) and row["holding_horizon_hours"]==24 for row in (edge,funding)):
            raise ValueError("different or unknown horizon from fixed 24h research design")
        start=rf.timestamp(decision); end=start+timedelta(hours=24)
        for row in (edge,funding):
            if rf.timestamp(row["forecast_start_at"])!=start or rf.timestamp(row["forecast_end_at"])!=end:
                raise ValueError("misaligned or locked forecast window")
            if not _num(row.get("candidate_quantity")) or row["candidate_quantity"]!=book["modeled_quantity"]:
                raise ValueError("forecast quantity does not match book")
        if edge.get("gross_edge_basis")!="MID_TO_MID_BEFORE_EXECUTION_AND_FUNDING" or not _num(edge.get("entry_reference_mid")) or edge["entry_reference_mid"]!=book["reference_mid"]:
            raise ValueError("unproven quote-relative gross edge accounting")
        p,gain,loss=(edge[k] for k in ("probability","gross_gain_usdt","gross_loss_usdt"))
        fees=(edge["entry_fee_usdt"],edge["exit_fee_usdt"],edge["exit_spread_and_slippage_usdt"],book["entry_spread_and_slippage_usdt"])
        signed=funding["expected_signed_funding_usdt"]
        if not all(_num(v) for v in (p,gain,loss,signed,*fees)) or not 0<=p<=1 or gain<=0 or loss<=0 or any(v<0 for v in fees):raise ValueError("invalid economics")
        execution=sum(fees); adverse=max(0.,-signed); favorable=max(0.,signed)
        base_cost=execution+adverse; stress_cost=2*base_cost
        gross=rf.expected_net(p,gain,loss,0.)
        base=rf.expected_net(p,gain,loss,base_cost); stress=rf.expected_net(p,gain,loss,stress_cost)
        if None in (gross,base,stress):raise ValueError("nonfinite economics")
        base+=favorable;stress+=favorable
        if not all(_num(v) for v in (execution,base_cost,stress_cost,gross,base,stress)):raise ValueError("nonfinite economics")
        return {"modeled_base_net_usdt":base,"modeled_double_adverse_net_usdt":stress,"base_adverse_cost_usdt":base_cost,"stress_adverse_cost_usdt":stress_cost,"expected_price_edge_usdt":gross,"expected_signed_funding_usdt":signed,"exit_cost_usdt":fees[1]+fees[2],"gross_loss_usdt":loss,"break_even_without_favorable_funding":rf.break_even(gain,loss,base_cost),"stress_break_even_without_favorable_funding":rf.break_even(gain,loss,stress_cost)}
    econ=None
    try:econ=economics()
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError):pass
    if econ is not None:
        base=econ["modeled_base_net_usdt"];stress=econ["modeled_double_adverse_net_usdt"]
        parts["RF12"]=_result(PASS if base>0 and stress>0 else KILL,**econ)
        signed=econ["expected_signed_funding_usdt"];gross=econ["expected_price_edge_usdt"];cost=econ["exit_cost_usdt"]
        b=rf.funding_horizon(signed,gross,cost);s=rf.funding_horizon(signed if signed>=0 else 2*signed,gross,2*cost)
        parts["RF10"]=_result(_merge(b,s),base_horizon=b,stress_horizon=s)
    checks["funding"]=parts["RF10"]["verdict"];checks["net_edge"]=parts["RF12"]["verdict"]
    def run_drawdown():
        equity=sections["sizing"]["equity_usdt"]; peak=sections["drawdown"]["peak_equity_usdt"]
        mult=rf.drawdown_multiplier(equity,peak)
        if not _num(mult):raise ValueError("invalid equity history")
        return _result(PASS if mult==1 else WARN,multiplier=mult)
    parts["RF13"]=_safe(run_drawdown)
    seen=None;losses=None;cash=None;counts=None;duplicates=None
    try:seen,losses,cash,counts,duplicates=_risk_ledger(sections["portfolio"],(account,venue,position))
    except (ValueError,TypeError,KeyError,OverflowError):pass
    def run_size():
        row=sections["sizing"];equity=row["equity_usdt"];notional=parts["RF11"]["modeled_notional_usdt"]
        cost_fraction=econ["stress_adverse_cost_usdt"]/notional; mult=parts["RF13"]["multiplier"]
        stop=row["stop_distance"]
        if not _num(stop) or not 0<stop<=1:raise ValueError("invalid stop distance")
        effective_stop=max(stop,econ["gross_loss_usdt"]/notional)
        free=row["free_cash_usdt"]
        if row.get("free_cash_before_pending_reserves") is not True or not _num(free) or free<0 or cash is None:
            raise ValueError("unknown cash basis or pending cash coverage")
        available=max(0.,free-cash)
        cap=rf.size_cap(equity,row["risk_fraction"],effective_stop,available,cost_fraction)
        if not _num(cap):raise ValueError("invalid size cap")
        adjusted=cap*mult; candidate_risk=notional*effective_stop+econ["stress_adverse_cost_usdt"]
        if not all(_num(x) for x in (adjusted,candidate_risk)):raise ValueError("invalid candidate risk")
        return _result(PASS if notional<=adjusted else KILL,base_cap_usdt=cap,drawdown_adjusted_cap_usdt=adjusted,modeled_candidate_stressed_loss_usdt=candidate_risk,available_cash_after_pending_reserves_usdt=available)
    parts["RF07"]=_safe(run_size)
    def run_budget():
        if seen is None:raise ValueError("unknown positions")
        row=sections["portfolio"];equity=sections["sizing"]["equity_usdt"]
        left=rf.budget_remaining(equity,row["risk_fraction"],losses,parts["RF07"]["modeled_candidate_stressed_loss_usdt"])
        if not _num(left):raise ValueError("unknown budget")
        return _result(PASS if left>=0 else KILL,remaining_stressed_budget_usdt=left,unique_positions=counts["positions"],unique_pending_orders=counts["pending_orders"],unique_pending_reserves=counts["pending_reserves"],duplicates_collapsed=duplicates,pending_cash_in_candidate_account_usdt=cash)
    parts["RF14"]=_safe(run_budget)
    checks["risk_budget"]=_merge(*(parts[k]["verdict"] for k in ("RF07","RF13","RF14")))
    def candidate_series():
        row=sections["returns"]
        if row.get("candidate_strategy_id")!=strategy:raise ValueError("candidate series mismatch")
        return row,*_series(row["candidate"],decision,row)
    def run_correlation():
        row,times,values=candidate_series()
        if seen is None or row.get("comparators_complete") is not True or not isinstance(row.get("comparators"),list):raise ValueError("unverified comparison set")
        if rf.correlation(values,values) is None:raise ValueError("constant or invalid returns")
        required={v[4] for v in seen.values()}; actual={}; pairs={}
        for comp in row["comparators"]:
            ident=comp["strategy_id"]
            if not _text(ident) or ident in actual:raise ValueError("duplicate comparison identity")
            t,r=_series(comp["points"],decision,row)
            if t!=times:raise ValueError("unaligned return timestamps")
            if ident==strategy and r!=values:raise ValueError("same strategy identity inconsistent history")
            corr=rf.correlation(values,r)
            if not _num(corr):raise ValueError("unavailable correlation")
            actual[ident]=True;pairs[ident]=corr
        if set(actual)!=required:raise ValueError("incomplete open-strategy comparison set")
        return _result(KILL if any(c>=CORR_CAP for c in pairs.values()) else PASS,correlations=pairs)
    parts["RF08"]=_safe(run_correlation);checks["correlation"]=parts["RF08"]["verdict"]
    def run_beta():
        row,times,values=candidate_series()
        if not _text(row.get("benchmark_id")) or row["benchmark_id"]==strategy:raise ValueError("unknown benchmark")
        t,benchmark=_series(row["benchmark"],decision,row)
        if t!=times:raise ValueError("unaligned benchmark")
        beta=rf.hedge_beta(values,benchmark)
        if not _num(beta):raise ValueError("unknown hedge beta")
        return _result(PASS,descriptive_beta=beta,hedge_instruction=False)
    parts["RF09"]=_safe(run_beta)
    for name in ("unlock","regime"):
        row=sections.get(name,{})
        v=row.get("verdict")
        if v in VERDICTS and row.get("externally_validated") is True:checks[name]=v
    # Missing/malformed any required metric (including diagnostic beta) yields unavailable data.
    checks["data"]=PASS if len(sections)==10 and all(parts[k]["verdict"]!=UNAVAILABLE for k in parts) and all(checks[k]!=UNAVAILABLE for k in ("unlock","regime")) else UNAVAILABLE
    return finish()

"""PT01/PT02: fixed, synthetic matched-opportunity benchmark. No execution."""
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from collections import Counter
from closed_candle_confluence import snapshot, BAR_MS, CUTOFF_MS

FACTORS = ('directional_body', 'relative_volume', 'ema_alignment', 'vwap_alignment')
ARMS = ('BOS', 'SCORE', *('NO_' + f.upper() for f in FACTORS))
HOLD_MS = 4 * BAR_MS
LATENCY_MS = 250
QUOTE_WINDOW_MS = 1000
NOTIONAL = 100.0  # equal fixed mid-notional, no compounding/leverage
FEE = .0008
SLIP = .0002


@dataclass(frozen=True)
class Quote:
    venue: str
    instrument: str
    available_ms: int
    bid: float
    ask: float
    bid_qty: float
    ask_qty: float


@dataclass(frozen=True)
class Opportunity:
    candles: tuple
    decision_ms: int
    venue: str
    instrument: str
    quotes: tuple
    # Signed complete funding cashflow for this exact synthetic size + holding path.
    # None means missing evidence, not zero.
    funding_cashflow: float | None


def _numeric(x):
    return type(x) in (float, int) and abs(x) <= 1e15 and math.isfinite(x)


def classify(packet):
    """Fixed 4/5 including BOS; drop one non-BOS factor, 3/4 incl BOS."""
    if packet['reason'] == 'missing_or_degenerate_feature':
        raise ValueError('missing or degenerate features')
    longs, shorts = packet['long_factors'], packet['short_factors']
    if longs['prior_range_break'] and shorts['prior_range_break']:
        raise ValueError('conflicting range break')
    side = 'LONG' if longs['prior_range_break'] else 'SHORT' if shorts['prior_range_break'] else 'SKIP'
    if side == 'SKIP':
        return side, dict.fromkeys(ARMS, 'SKIP')
    factors = longs if side == 'LONG' else shorts
    labels = {'BOS': side, 'SCORE': side if sum(factors.values()) >= 4 else 'SKIP'}
    for dropped in FACTORS:
        labels['NO_' + dropped.upper()] = side if sum(factors[f] for f in FACTORS if f != dropped) >= 2 else 'SKIP'
    if labels['SCORE'] != packet['research_label']:
        raise ValueError('feature-score contract mismatch')
    return side, labels


def _first_quote(quotes, threshold):
    # Strictly after threshold, no same close or receipt-time fill.
    quote = next((q for q in quotes if q.available_ms > threshold), None)
    if quote is None or quote.available_ms > threshold + QUOTE_WINDOW_MS:
        raise ValueError('no eligible timely quote')
    return quote


def _fills(case, side):
    if not _numeric(case.funding_cashflow):
        raise ValueError('missing funding cashflow')
    if not isinstance(case.quotes, (tuple, list)):
        raise ValueError('malformed quote sequence')
    quotes = tuple(case.quotes)
    for i, q in enumerate(quotes):
        if (not isinstance(q, Quote) or (q.venue, q.instrument) != (case.venue, case.instrument)
                or type(q.available_ms) is not int or not case.decision_ms <= q.available_ms < CUTOFF_MS
                or (i and q.available_ms <= quotes[i-1].available_ms)
                or not all(_numeric(x) and x > 0 for x in (q.bid,q.ask,q.bid_qty,q.ask_qty))
                or q.bid > q.ask):
            raise ValueError('bad/mixed/unsorted quote')
    entry = _first_quote(quotes, case.decision_ms + LATENCY_MS)
    exit_q = _first_quote(quotes, entry.available_ms + HOLD_MS)
    em, xm = (entry.bid + entry.ask)/2, (exit_q.bid + exit_q.ask)/2
    qty = NOTIONAL / em
    if not _numeric(qty) or qty <= 0:
        raise ValueError('invalid quantity')
    if side == 'LONG':
        ep, xp, d = entry.ask * (1+SLIP), exit_q.bid * (1-SLIP), 1
        depth = min(entry.ask_qty, exit_q.bid_qty)
    else:
        ep, xp, d = entry.bid * (1-SLIP), exit_q.ask * (1+SLIP), -1
        depth = min(entry.bid_qty, exit_q.ask_qty)
    if qty > depth:
        raise ValueError('insufficient displayed depth')
    gross = d*(xm-em)*qty
    price_pnl = d*(xp-ep)*qty
    fees = FEE*(ep+xp)*qty
    friction = gross-price_pnl+fees
    funding = case.funding_cashflow
    base = gross-friction+funding
    stress = gross-2*friction+2*min(funding,0)+max(funding,0)
    if not all(_numeric(x) for x in (gross, price_pnl, fees, friction, base, stress)) or friction < 0:
        raise ValueError('invalid cashflow')
    return {'entry_ms':entry.available_ms, 'exit_ms':exit_q.available_ms,'qty':qty,
            'gross_mid_pnl':gross,'friction':friction,'fees':fees,'funding':funding,
            'net':base,'net_2x':stress}


def _week(t):
    v = datetime.fromtimestamp(t/1000, tz=timezone.utc).isocalendar()
    return f'{v.year}-W{v.week:02d}'


def _metrics(rows, arm):
    trades = [r for r in rows if r['labels'][arm] != 'SKIP']
    def metric(key):
        return math.fsum(r['fills'][key] for r in trades)
    net, stressed = metric('net'), metric('net_2x')
    peak = equity = 1000.; dd = 0.
    # Realized exit sequence only (not portfolio DD or concurrent risk accounting).
    for r in sorted(trades, key=lambda x:(x['fills']['exit_ms'], x['id'])):
        equity += r['fills']['net']; peak=max(peak,equity); dd=max(dd,peak-equity)
    return {'opportunities':len(rows),'trades':len(trades), 'skips':len(rows)-len(trades),
            'net_usdt':net,'net_2x_usdt':stressed,
            'net_per_opportunity':net/len(rows) if rows else None,
            'net_per_trade':net/len(trades) if trades else None,
            'realized_exit_sequence_dd_usdt':dd if rows else None}


def _common_stress(rows):
    # Rank by the BOS control ONCE; every arm loses identical IDs/weeks.
    trade_order = sorted(rows, key=lambda r:(-r['fills']['net'],r['id']))
    weeks = {}
    for r in rows:
        k=_week(r['decision_ms']); weeks.setdefault(k,[]).append(r['fills']['net'])
    week_order = sorted(weeks,key=lambda k:(-math.fsum(weeks[k]),k))
    result = {}
    for label, drop in [('without_best_5_bos_trades', set(r['id'] for r in trade_order[:5])),
                        ('without_best_5_bos_weeks', {r['id'] for r in rows if _week(r['decision_ms']) in week_order[:5]})]:
        kept=[r for r in rows if r['id'] not in drop]
        result[label]={'removed_ids':sorted(drop),'status':'SYNTHETIC' if kept else 'INSUFFICIENT_SAMPLE',
                       'arms':{arm:_metrics(kept,arm) for arm in ARMS} if kept else None}
    return result


def compare(cases, *, data_kind):
    if data_kind != 'synthetic':
        raise ValueError('only synthetic fixture permitted; historical gate blocked')
    rows=[]; excluded=[]; non_bos=0; seen=set(); skipped_invalid=0
    for case in cases:
        if not isinstance(case, Opportunity):
            raise ValueError('malformed opportunity')
        if not case.candles:
            raise ValueError('missing candle history')
        try:
            key=(case.venue,case.instrument,case.candles[-1].end_ms)
            if key in seen:
                raise ValueError('duplicate opportunity')
            seen.add(key)
            # Even invalid/late inputs cannot enter valid denominator.
            packet=snapshot(case.candles, decision_ms=case.decision_ms, data_kind=data_kind,
                            venue=case.venue, instrument=case.instrument)
            side, labels=classify(packet)
        except (ValueError,TypeError,AttributeError) as e:
            skipped_invalid+=1; excluded.append({'reason':str(e),'phase':'features_or_id'}); continue
        if side=='SKIP':
            non_bos+=1; continue
        ident=f'{key[0]}:{key[1]}:{key[2]}'
        try:
            fills=_fills(case,side)
        except ValueError as e:
            excluded.append({'id':ident,'reason':str(e),'phase':'execution_or_funding'}); continue
        rows.append({'id':ident,'side':side,'decision_ms':case.decision_ms,'labels':labels,'fills':fills})
    # Never present a partially paired result as a completed comparison.
    complete=bool(rows) and not excluded
    report={'data_kind':'synthetic','status':'SYNTHETIC_ONLY' if complete else 'INSUFFICIENT_EVIDENCE',
            'execution_authorized':False,'historical_profitability_proven':False,
            'portfolio_drawdown':None,'input_cases':len(rows)+len(excluded)+non_bos,
            'valid_non_bos':non_bos,'paired_bos':len(rows),'invalid_features':skipped_invalid,
            'excluded':excluded,'rows':rows,'arms':None,'paired_deltas':None,'stress':None,'by_side':None}
    if complete:
        report['arms']={arm:_metrics(rows,arm) for arm in ARMS}
        base=report['arms']['BOS']['net_usdt']
        report['paired_deltas']={arm:report['arms'][arm]['net_usdt']-base for arm in ARMS}
        report['by_side']={s:{arm:_metrics([r for r in rows if r['side']==s],arm) for arm in ARMS} for s in ('LONG','SHORT')}
        report['stress']=_common_stress(rows)
    return report

"""V12.137. Offline cross-account snapshot. No ledger/network access."""
from collections import Counter
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paper133 import audit

MR = {f'mr-paper-mr{i:02}': f'MR{i:02}' for i in range(7, 11)}
BRANCHES = tuple(audit.SPECS) + tuple(MR)
MR_MAX_AGE = 90 * 60 * 1000  # one hourly cycle plus scheduler delay
MR_COST = .0008  # mr_paper/engine.py, both sides including liquidation reserve


def require(condition):
    if not condition:
        raise ValueError('inconsistent MR evidence')


def agrees(actual, expected):
    require(audit.number(actual) and audit.number(expected)
            and math.isclose(actual, expected, rel_tol=0, abs_tol=1e-8))


def source_id(value):
    return isinstance(value, str) and re.fullmatch('[1-9][0-9]*', value)


def signal_gap(row):
    status = row.get('source_status', '').split(' · ')[0]
    return (row.get('signal_source') in (None, 'unavailable') or
            status in ('Quelle fehlt', 'Kalender veraltet', 'Kalender unvollständig',
                       'Älterer Forschungsstand', 'Keine aktuelle Bärenphase',
                       'Sektordaten fehlen oder sind veraltet'))


def ledger(s, bot, now):
    """Reconcile closed and marked trades from their own costs and signed funding."""
    held, closed = s['positions'], s['closed']
    require(isinstance(held, dict) and len(held) <= 3 and isinstance(closed, list))
    require(isinstance(s['used'], list) and all(isinstance(k, str) and k for k in s['used']))
    require(all(p['symbol'] == sym and 'exit' not in p for sym, p in held.items()))
    rows = closed + list(held.values())
    require(len(rows) == len(s['used']) == len(set(s['used']))
            and {p['key'] for p in rows} == set(s['used']))
    for i, p in enumerate(rows):
        require(isinstance(p['symbol'], str) and re.fullmatch('[A-Z0-9]+', p['symbol'])
                and source_id(p['source']) and type(p['side']) is int
                and p['side'] == (1 if bot == 'MR10' else -1))
        require(all(audit.integer(p[k], 1) for k in ('at', 'updated', 'due')))
        # The executable ticker can predate the run by up to 90 seconds.
        require(s['start'] - 90 <= p['at'] <= p['updated'] <= now
                and p['at'] < p['due'])
        if i < len(closed):
            require(audit.integer(p['exit']) and p['exit'] == p['updated'] >= p['due'])
        else:
            require(s['last'] - 90 <= p['updated'] < p['due'])
        require(all(audit.number(p[k]) and p[k] > 0 for k in ('entry', 'mark', 'qty'))
                and audit.number(p['funding']))
        agrees(p['qty'] * p['entry'], 100)
        agrees(p['gross'], p['side'] * p['qty'] * (p['mark'] - p['entry']))
        agrees(p['cost'], MR_COST * p['qty'] * (p['mark'] + p['entry']))
        agrees(p['net'], p['gross'] + p['funding'] - p['cost'])
    agrees(s['equity'], 1000 + math.fsum(p['net'] for p in rows))
    return dict(realized_net_usdt=math.fsum(p['net'] for p in closed),
                reported_cost_usdt=math.fsum(p['cost'] for p in rows),
                reported_funding_usdt=math.fsum(p['funding'] for p in rows),
                closed=len(closed), open=len(held))


def inspect_mr(branch, entry, now_ms):
    bot = MR[branch]
    row = dict(branch=branch, version=bot, family='mr', role='paper', health='missing')
    if entry is None:
        return row
    try:
        require(isinstance(entry, dict) and set(entry) == {'raw', 'blob_sha'})
        raw = entry['raw']
        require(isinstance(raw, str) and len(raw.encode()) <= audit.MAX_BLOB
                and audit.blob_sha(raw) == entry['blob_sha'])
        s = audit.decode(raw)
        require(isinstance(s, dict) and s['bot'] == bot and s['paper'] is True
                and s.get('live', False) is False and s['initial'] == 1000
                and type(s['halt']) is bool and isinstance(s['status'], str)
                and (source_id(s['source']) or s['source'] == 'unavailable'))
        now = now_ms // 1000
        require(audit.integer(s['start'], 1) and audit.integer(s['last'], 1)
                and s['start'] <= s['last'] <= now)
        values = ledger(s, bot, now)
        total = s['equity'] - 1000
        peak = audit.metric(s, 'peak', minimum=max(1000, s['equity']))
        dd = audit.metric(s, 'max_dd', minimum=0)
        require(dd + 1e-10 >= 1 - s['equity'] / peak and s['halt'] == (dd >= .15))
        stress = total - values['reported_cost_usdt']
        require(all(audit.number(x) for x in (*values.values(), total, stress, dd * 100)))
        health = 'fresh' if now_ms - s['last'] * 1000 <= MR_MAX_AGE else 'stale'
        risk = 'halt' if s['halt'] else None
        activity = ('risk_pause_or_halt' if risk else 'has_closed_trades' if values['closed']
                    else 'has_open_position' if values['open'] else 'no_closed_or_open_trades')
        return dict(row, **values, health=health, source_blob_sha=entry['blob_sha'],
                    source_status=s['status'], signal_source=s['source'],
                    start_ms=s['start'] * 1000, observed_ms=s['last'] * 1000, heartbeat_ms=None,
                    initial_usdt=1000, equity_usdt=s['equity'], total_net_usdt=total,
                    stress_total_usdt=stress, max_drawdown_pct=dd * 100,
                    pending=None, blocked=None, missed=None, risk_status=risk,
                    coverage=None, activity=activity)
    except (ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        return dict(row, health='invalid')


def report(bundle, now_ms):
    if not isinstance(bundle, dict) or set(bundle) - set(BRANCHES):
        raise ValueError('invalid account bundle')
    result = audit.audit({k: v for k, v in bundle.items() if k in audit.SPECS}, now_ms)
    rows = result['accounts']
    rows.extend(inspect_mr(b, bundle.get(b), now_ms) for b in MR)
    for r in rows:
        warnings = r['warnings'] = []
        if r['health'] != 'fresh':
            warnings.append(r['health'])
        if 'total_net_usdt' not in r:
            continue
        r['return_pct'] = r['total_net_usdt'] / r['initial_usdt'] * 100
        if not r['closed']:
            warnings.append('no_closed_trades')
        if r['open']:
            warnings.append('includes_open_marks')
        if r['risk_status']:
            warnings.append('risk_pause_or_halt')
        if r['family']=='mr' and signal_gap(r):
            warnings.append('missing_signal_source')
        if r['stress_total_usdt'] is None:
            warnings.append('stress_unavailable')
        elif r['total_net_usdt'] > 0 >= r['stress_total_usdt']:
            warnings.append('profit_lost_under_stress')
    result['counts'] = dict(Counter(r['health'] for r in rows))
    result['limitations'].extend([
        'MR funding is signed cash flow, MR stress doubles transaction costs only',
        'MR freshness covers account writes, not signal completeness or funding verification',
        'Git blob identity does not authenticate the supplied branch or retrieval time'])
    return result

"""V12.139. Snapshot-only regime watchlist, never an order or allocation.

Use the published V12.126 confirmed phase, never the intraday raw signal.
Thirty closes is a conservative screening choice, not a significance test.
The two single-regime accounts use different clocks and cost models. Do not
rank by absolute gains or assign a mixed account's lifetime PnL to one side.
"""
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paper133 import audit

MIN_CLOSED = 30
SWITCH = 'v12-phase-switch'
BEAR = 'mr-paper-mr09'
BULL = 'v12-phase-bull'
VERSIONS = {BEAR: 'MR09', BULL: 'V12.128', SWITCH: 'V12.127'}


def _barometer(receipt, now):
    if not isinstance(receipt, dict) or set(receipt) != {'raw', 'blob_sha'}:
        raise ValueError
    raw = receipt['raw']
    if (not isinstance(raw, str) or len(raw.encode()) > audit.MAX_BLOB
            or audit.blob_sha(raw) != receipt['blob_sha']):
        raise ValueError
    b = audit.decode(raw)
    if not isinstance(b, dict):
        raise ValueError
    day, fetched, phase = b['day'], b['fetched'], b['phase']
    if (not audit.integer(now, 1) or not audit.integer(fetched, 1)
            or not audit.integer(day, audit.DAY)
            or not 0 <= now - fetched <= 30 * audit.HOUR
            or day != fetched // audit.DAY * audit.DAY
            or b['asof'] != datetime.fromtimestamp(
                (day - audit.DAY) // 1000, timezone.utc).date().isoformat()
            or not audit.integer(b['count'], 25)
            or phase not in ('bear', 'bull', 'neutral')):
        raise ValueError
    if phase != 'neutral' and not (b['raw'] == b['btc_phase'] == b['alt_phase'] == phase):
        raise ValueError
    return b


def _check(branch, rows, now):
    matches = [r for r in rows if isinstance(r, dict) and r.get('branch') == branch]
    if len(matches) != 1:
        return 'Konto fehlt oder ist doppelt'
    row = matches[0]
    observed = row.get('observed_ms')
    if (row.get('version') != VERSIONS[branch] or row.get('role') != 'paper'
            or row.get('health') != 'fresh' or not audit.integer(observed, 1)
            or observed > now):
        return 'Kein aktueller, geprüfter Paperstand'
    if branch == BEAR and row.get('signal_source') in (None, 'unavailable'):
        return 'Signalquelle fehlt'
    if row.get('risk_status') is not None:
        return 'Risikopause'
    if branch == SWITCH:
        return 'Long und Short im Kontostand gemeinsam erfasst'
    if not audit.integer(row.get('closed'), MIN_CLOSED):
        return f'Weniger als {MIN_CLOSED} Abschlüsse'
    dd = row.get('max_drawdown_pct')
    if not audit.number(dd) or not 0 <= dd < 15:
        return 'Rückgang unbekannt oder mindestens 15 %'
    total, realized, stress = (row.get(k) for k in (
        'total_net_usdt', 'realized_net_usdt', 'stress_total_usdt'))
    if not all(audit.number(x) for x in (total, realized, stress)) or stress > total:
        return 'Kostendaten fehlen oder sind widersprüchlich'
    if min(total, realized, stress) <= 0:
        return 'Netto, realisiert oder bei doppelten Handelskosten nicht positiv'
    return None


def select(receipt, accounts, now_ms):
    """Use accounts.report(..., now_ms)['accounts'] from the same observation."""
    result = dict(phase='unknown', asof=None, status='unavailable',
                  reason='Barometer fehlt, ist veraltet oder widersprüchlich',
                  candidates=[], selected=[], checks={})
    try:
        bar = _barometer(receipt, now_ms)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError):
        return result
    phase = bar['phase']
    result.update(phase=phase, asof=bar['asof'], fetched_ms=bar['fetched'],
                  source_blob_sha=receipt['blob_sha'], count=bar['count'])
    if phase == 'neutral':
        result.update(status='neutral', reason='Keine bestätigte Richtung')
        return result
    candidates = [BEAR if phase == 'bear' else BULL, SWITCH]
    selected = result['selected']
    for branch in candidates:
        reason = _check(branch, accounts, now_ms)
        result['checks'][branch] = reason or 'Zur Beobachtung'
        if reason is None:
            selected.append(branch)
    result.update(candidates=candidates, status='observe' if selected else 'insufficient',
                  reason=('Nur zur Beobachtung, keine Handelsfreigabe' if selected else
                          'Kein ausreichender Nachweis nach Kosten'))
    return result

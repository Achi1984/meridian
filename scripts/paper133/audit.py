"""Offline inspection of already published V12 paper state. Never executes."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

HOUR = 3600000
DAY = 24 * HOUR
MAX_BLOB = 512 * 1024
MAX_BUNDLE = 16 * 1024 * 1024

# Branch, frozen identity, accounting family, role, start capital, mode, variant/market.
SPECS = {
    'v12-algo-paper': ('V12.49','single','paper',1000,'paper','ALGO'),
    'v12-algo-120': ('V12.61','single','paper',1000,'paper','ALGO'),
    'v12-algo-240': ('V12.67','single','paper',1000,'paper','ALGO'),
    'v12-icp-paper': ('V12.55','single','paper',1000,'paper','ICP'),
    'v12-icp-120': ('V12.62','single','paper',1000,'paper','ICP'),
    'v12-icp-240': ('V12.68','single','paper',1000,'paper','ICP'),
    'v12-ena-240': ('V12.73','single','paper',1000,'paper','ENA'),
    'v12-etc-240': ('V12.74','single','forward',1000,'paper','ETC'),
    'v12-ltc-240': ('V12.74','single','forward',1000,'paper','LTC'),
    'v12-ena-480': ('V12.85','single','paper',1000,'paper','ENA'),
    'v12-ltc-480': ('V12.86','single','paper',1000,'paper','LTC'),
    'v12-icp-480': ('V12.87','single','forward',1000,'paper','ICP'),
    'v12-etc-480': ('V12.87','single','forward',1000,'paper','ETC'),
    'v12-algo-480': ('V12.91','single','forward',1000,'paper','ALGO'),
    'v12-portfolio-5000': ('V12.92','basket','paper',5000,'fixed',None),
    'v12-corr-5000': ('V12.97','basket','paper',5000,'corr',None),
    'v12-maker108': ('V12.103','maker','paper',5000,'maker',None),
    'v12-young-fixed': ('V12.115','young','paper',1000,'maker','fixed'),
    'v12-young-adaptive': ('V12.116','young','paper',1000,'maker','adaptive'),
    'v12-phase-switch': ('V12.127','phase','paper',1000,None,'switch'),
    'v12-phase-bull': ('V12.128','phase','paper',1000,None,'bull'),
}
LEGACY_ROLE = {'v12-algo-paper','v12-algo-120','v12-algo-240',
               'v12-icp-paper','v12-icp-120','v12-icp-240'}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def decode(raw):
    def invalid(_):
        raise ValueError('nonfinite JSON')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def blob_sha(raw):
    data = raw.encode('utf8')
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def metric(s, key, *, optional=False, count=False, minimum=None):
    if optional and key not in s:
        return None
    v = s.get(key)
    if not (integer(v) if count else number(v)) or (minimum is not None and v < minimum):
        raise ValueError('invalid metric ' + key)
    return v


def string_set(value):
    if (not isinstance(value, list) or not all(isinstance(x, str) and x for x in value)
            or len(value) != len(set(value))):
        raise ValueError('invalid market list')
    return set(value)


def inspect(branch, entry, now):
    version, family, role, initial, mode, variant = SPECS[branch]
    row = dict(branch=branch, version=version, family=family, role=role, health='missing')
    if entry is None:
        return row
    try:
        if not isinstance(entry, dict) or set(entry) != {'blob_sha','raw'}:
            raise ValueError('invalid envelope')
        raw, sha = entry['raw'], entry['blob_sha']
        if (not isinstance(raw, str) or len(raw.encode('utf8')) > MAX_BLOB
                or not isinstance(sha, str) or not re.fullmatch('[0-9a-f]{40}', sha)
                or blob_sha(raw) != sha):
            raise ValueError('invalid blob')
        s = decode(raw)
        if not isinstance(s, dict):
            raise ValueError('invalid state')
        if (s.get('version') != version or s.get('live') is not False
                or not number(s.get('initial')) or s['initial'] != initial
                or (s.get('role', role if branch in LEGACY_ROLE else None) != role)
                or (mode is not None and s.get('mode') != mode)):
            raise ValueError('identity mismatch')
        if family == 'single' and s.get('market') != variant + '-USDT-SWAP':
            raise ValueError('market mismatch')
        if family in ('young','phase') and s.get('variant') != variant:
            raise ValueError('variant mismatch')
        start, observed = s.get('start'), s.get('observed_until')
        if not integer(start, 1) or not integer(observed) or observed > now:
            raise ValueError('invalid observation timestamp')
        if observed and observed < start:
            raise ValueError('observation before start')
        status = s.get('status')
        if status not in ('warmup','observing','daily','halt'):
            raise ValueError('unknown source status')
        if family == 'single':
            if 'position' not in s or (s['position'] is not None and not isinstance(s['position'], dict)):
                raise ValueError('invalid position')
            opened = int(s['position'] is not None)
        else:
            if not isinstance(s.get('positions'), dict):
                raise ValueError('invalid positions')
            opened = len(s['positions'])
        closed = metric(s,'closed',count=True)
        equity = metric(s,'equity')
        net = metric(s,'net')
        total_net = equity - initial
        if not number(total_net):
            raise ValueError('invalid total net')
        if family in ('maker','young','phase'):
            if not math.isclose(net, total_net, rel_tol=0, abs_tol=0.00001):
                raise ValueError('equity/net mismatch')
            realized = metric(s,'realized')
        else:
            # The single-account and basket engines store realized net.
            realized = net
        cost = metric(s,'cost',optional=True,minimum=0)
        funding = metric(s,'funding',optional=True)
        blocked = metric(s,'blocked',optional=True,count=True)
        missed = metric(s,'missed',optional=True,count=True)
        risk = status if status in ('daily','halt') else None
        dd = metric(s,'max_dd',optional=True,minimum=0)
        stressed = metric(s,'equity_stress',optional=True)
        pending = None
        if family in ('maker','young'):
            if not isinstance(s.get('pending'), dict):
                raise ValueError('invalid pending')
            pending = len(s['pending'])
        coverage = None
        if family == 'young':
            young, eligible = string_set(s.get('young')), string_set(s.get('eligible'))
            if not eligible <= young:
                raise ValueError('invalid eligibility')
            coverage = dict(eligible=len(eligible), universe=len(young))
        if family == 'maker':
            c = s.get('coverage')
            if not isinstance(c,dict):
                raise ValueError('invalid coverage')
            a, b, d = (string_set(c.get(k)) for k in ('available','incomplete','unavailable'))
            if a&b or a&d or b&d:
                raise ValueError('duplicate coverage')
            coverage = dict(eligible=len(a), universe=len(a|b|d))
        if family == 'phase':
            # Scheduled daily at UTC 00/01/02:09; late-entry cutoff is 03:00.
            heartbeat = s.get('heartbeat')
            if (not integer(heartbeat, 1) or heartbeat > now or start % DAY
                    or (observed and observed % DAY)
                    or (status == 'warmup') != (observed == 0)
                    or (observed and heartbeat < observed)):
                raise ValueError('invalid daily checkpoint')
            day = now // DAY * DAY
            expected = day if now-day >= 3*HOUR else day-DAY
            if observed == 0 and expected < start and now-heartbeat <= 30*HOUR:
                health = 'warmup'
            elif observed == 0 or observed < expected or now-heartbeat > 30*HOUR:
                health = 'stale'
            else:
                health = 'fresh'
        else:
            heartbeat = None  # observation is a candle close, not a process heartbeat
            if status == 'warmup' and now < start and not opened and not closed:
                health = 'warmup'
            elif status == 'warmup' or not observed or now-observed > HOUR:
                health = 'stale'
            else:
                health = 'fresh'
        # This is an observation classification, not a policy or causal inference.
        activity = ('risk_pause_or_halt' if risk else 'has_closed_trades' if closed else
                    'has_open_position' if opened else 'pending' if pending else
                    'blocked_entries_observed' if blocked else 'no_closed_or_open_trades')
        return dict(row, health=health, source_blob_sha=sha, source_status=status,
                    start_ms=start, observed_ms=observed or None, heartbeat_ms=heartbeat,
                    initial_usdt=initial, equity_usdt=equity,
                    total_net_usdt=total_net, realized_net_usdt=realized,
                    reported_cost_usdt=cost, reported_funding_usdt=funding,
                    stress_total_usdt=None if stressed is None else stressed-initial,
                    max_drawdown_pct=dd, closed=closed, open=opened, pending=pending,
                    blocked=blocked, missed=missed, risk_status=risk,
                    coverage=coverage, activity=activity)
    except (ValueError, TypeError, UnicodeError, OverflowError, RecursionError):
        return dict(row, health='invalid')


def audit(bundle, now):
    if not integer(now,1) or not isinstance(bundle,dict):
        raise ValueError('invalid audit envelope')
    unexpected = sorted(set(bundle)-set(SPECS))
    if unexpected:
        raise ValueError('unknown source branch')
    rows = [inspect(branch, bundle.get(branch), now) for branch in SPECS]
    return dict(schema=1, mode='read_only_paper_snapshot', as_of_ms=now,
                counts=dict(Counter(r['health'] for r in rows)),
                qualification='not_evaluated', accounts=rows,
                limitations=['not a process heartbeat or full ledger reconciliation',
                             'cost and funding use source-specific accounting',
                             'different start dates, no ranking or aggregate capital',
                             'no trading or promotion authority'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('--as-of-ms',type=int,required=True)
    args = parser.parse_args()
    with args.bundle.open('rb') as f:
        raw = f.read(MAX_BUNDLE+1)
    if len(raw) > MAX_BUNDLE:
        raise ValueError('bundle too large')
    print(json.dumps(audit(decode(raw),args.as_of_ms),ensure_ascii=False,
                     allow_nan=False,indent=2))


if __name__ == '__main__':
    main()

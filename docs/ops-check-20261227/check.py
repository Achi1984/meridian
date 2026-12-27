"""Offline cross-check of the frozen operational snapshot. No network or execution."""
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPORT = '84d5918928db770eaac7785bb45d102e8b037dfa'
VIENNA = ZoneInfo('Europe/Vienna')
LIMIT = int(datetime(2027, 1, 1, tzinfo=VIENNA).timestamp()*1000)


def require(ok, field):
    if not ok:
        raise ValueError(field)


def blob(path, digest):
    require(re.fullmatch('[a-f0-9]{40}', digest), 'Git ID')
    raw = path.read_bytes()
    actual = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    require(actual == digest, f'Prüfsumme {digest}')
    obj = json.loads(raw)
    require(isinstance(obj, dict), 'JSON')
    return obj


def number(x):
    require(type(x) in (float, int) and math.isfinite(x), 'Zahl')
    return x


def same(a, b, label):
    require(abs(number(a)-number(b)) < 1e-7, label)


def check(r, x, at):
    require(0 < number(r['start_ms']) <= number(r['observed_ms']) <= at < LIMIT, 'Zeit')
    for key in ('closed', 'open'):
        require(type(r[key]) is int and r[key] >= 0, key)
    flags = []
    if r['health'] != 'fresh':
        flags.append('Stand prüfen')
    if r['role'] == 'legacy':
        covered = r['covered_closed']
        require(type(covered) is int and 0 <= covered <= r['closed'], 'Abdeckung')
        if covered < r['closed'] or 'funding_gaps' in r['warnings']:
            require(r['total_net_usdt'] is None, 'Unvollständiges Netto')
            flags.append('Funding lückenhaft')
        else:
            number(r['total_net_usdt'])
        return flags
    require(r['role'] in ('paper', 'forward'), 'Rolle')
    mr = r['family'] == 'mr'
    require(x.get('live', False) is False and
            (x.get('paper') is True if mr else x['live'] is False), 'Modus')
    require(not (x.get('halt') or x.get('halted')), 'Stopp')
    same(r['start_ms'], x['start'] * (1000 if mr else 1), 'Start')
    same(r['observed_ms'], x['last']*1000 if mr else x['observed_until'], 'Beobachtung')
    same(r['initial_usdt'], x['initial'], 'Startwert')
    same(r['equity_usdt'], x['equity'], 'Kontowert')
    same(r['total_net_usdt'], x['equity']-x['initial'], 'Saldo')
    if not mr:
        same(r['total_net_usdt'], x['net'], 'Netto')
    same(r['closed'], len(x['closed']) if mr else x['closed'], 'Abschlüsse')
    single = r['family'] == 'single'
    same(r['open'], int(x['position'] is not None) if single else len(x['positions']), 'Offen')
    if single:
        require(r['reported_cost_usdt'] is None and r['reported_funding_usdt'] is None, 'Aufteilung')
        flags.append('Kosten nicht aufgeschlüsselt')
    else:
        for key in ('cost', 'funding'):
            value = (sum(number(t[key]) for t in x['closed'] + list(x['positions'].values()))
                     if mr else x[key])
            same(r['reported_'+key+'_usdt'], value, key)
    for k, label in [('blocked', 'blockiert'), ('missed', 'verpasst')]:
        if r.get(k) is not None:
            same(r[k], x[k], k)
            if r[k]:
                flags.append(f'{r[k]} {label}')
    if not r['closed']:
        flags.append('Noch kein Abschluss')
    return flags


def audit(folder):
    w = blob(folder/'report.json', REPORT)
    at = number(w['as_of_ms'])
    require(0 < at < LIMIT and w['capture_failed'] is False and
            w['mode'] == 'read_only_paper_snapshot' and w['schema'] == 1, 'Bericht')
    rows = w['accounts'] + w['legacy']
    require(len({r['branch'] for r in rows}) == len(rows) == 32, 'Konten')
    sources = {}
    for r in rows:
        digest = r['source_blob_sha']
        if digest not in sources:
            sources[digest] = blob(folder/'blobs'/digest, digest)
        try:
            r['notes'] = check(r, sources[digest], at)
        except (ValueError, KeyError, TypeError) as err:
            raise ValueError(f"{r['branch']} / {err}") from err
    return at, rows, len(sources)


if __name__ == '__main__':
    stamp, records, count = audit(Path(sys.argv[1]))
    print(len(records), 'Konten,', count, 'Quellen')
    if len(sys.argv) == 3:
        from dashboard import render
        Path(sys.argv[2]).write_text(render(stamp, records, count, REPORT), encoding='utf8')

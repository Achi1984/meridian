"""Calendar coverage audit for Guide810. No portfolio stitching."""
import csv
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'guide810'))
import study810 as guide

BOUNDS = {
    '2024': ('2024-01-01', '2024-12-01'),
    '2025': ('2025-01-01', '2025-12-01'),
    '2026': ('2026-01-01', '2026-12-01'),
    '23': ('2023-08-03', '2024-01-01'),
    'D24': ('2024-12-01', '2025-01-01'),
    'D25': ('2025-12-01', '2026-01-01'),
}
DAY = 86400


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def day(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()) // DAY


def validate(rows):
    seen = set()
    for r in rows:
        key = r['start'], r['coin']
        lo, hi = map(day, BOUNDS[r['window']])
        check(lo <= key[0] // DAY < hi, ('window', key))
        check(key not in seen, ('duplicate', key))
        seen.add(key)


def inputs():
    raw = Counter()
    strata = Counter()
    for line in (HERE / 'sources.sha256').read_text().splitlines():
        sha, name = line.split()
        path = ROOT / name
        check(hashlib.sha256(path.read_bytes()).hexdigest() == sha, name)
        if path.suffix != '.csv':
            continue
        with path.open() as f:
            for r in csv.DictReader(f):
                if 'mix' not in r.get('modes', '').split('+'):
                    continue
                coin = r.get('coin') or {'guide610': 'WLD', 'guide660': 'SOL'}[path.parent.name]
                t, side = int(r['start']), int(r['side'])
                window = r.get('window') or r['year']
                raw[t, coin, side, window, int(r['end']), r['kind']] += 1
                year = datetime.fromtimestamp(t, timezone.utc).year
                strata[f'{path.parent.name}/{coin}/{side}/{year}'] += 1
    groups = list(guide.groups(list(guide.read())))[:2]
    all_rows = [r for _, rows in groups for r in rows]
    validate(all_rows)
    imported = Counter(tuple(r[k] for k in ('start','coin','side','window','end','kind'))
                       for r in all_rows)
    check(imported == raw, 'unmatched raw keys')
    return [rows for _, rows in groups], strata


def replays(rows, cost):
    fills = guide.replay(rows, True, cost)
    separate = []
    for w in sorted({r['window'] for r in rows}, key=lambda w: BOUNDS[w]):
        separate.extend(guide.replay([r for r in rows if r['window'] == w], True, cost))
    check(fills == separate, 'cross-segment carry')
    result = {(t, c): (size, end) for t, c, size, end, *_ in fills}
    check(len(result) == len(fills), 'duplicate fill')
    return result


def coverage(t, start, exits):
    d = t // DAY
    first = day(start)
    missing = max(0, first - (d - 30))
    return missing, sum(d - 30 <= e // DAY < min(first, d) for e in exits)


def sql_control(rows, exits):
    db = sqlite3.connect(':memory:')
    try:
        db.execute('create table events(t int, coin text, first text)')
        db.execute('create table exits(e int)')
        db.executemany('insert into events values (?,?,?)',
                       [(r['start'], r['coin'], BOUNDS[r['window']][0]) for r in rows])
        db.executemany('insert into exits values (?)', [(e,) for e in exits])
        return {(t,c): (n,m) for t,c,n,m in db.execute("""
            WITH RECURSIVE offsets(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM offsets WHERE i<30),
            dates AS (SELECT t,coin,first,date(t,'unixepoch','-'||i||' days') d
                      FROM events CROSS JOIN offsets),
            counts AS (SELECT date(e,'unixepoch') d,count(*) k FROM exits GROUP BY 1)
            SELECT t,coin,sum(d<first),sum(case when d<first then coalesce(k,0) else 0 end)
            FROM dates LEFT JOIN counts USING(d) GROUP BY t,coin""")}
    finally:
        db.close()


def run():
    groups, strata = inputs()
    paths = [{k: replays(rows, k) for k in (1,3)} for rows in groups]
    out = {'raw_mix': dict(strata)}
    for i, rows in enumerate(groups):
        a,b = paths[i][1], paths[i][3]
        resized = {k for k in a.keys() & b.keys() if a[k][0] != b[k][0]}
        check((len(a),len(resized),len(b.keys()-a.keys()),len(a.keys()-b.keys()))
              == [(466,35,1,0),(147,5,3,1)][i], 'cycle01 reference')
        for cost, fills in paths[i].items():
            exits = [end for size,end in paths[1-i][cost].values()]
            ref = sql_control(rows, exits)
            spans = {}
            for r in rows:
                key = r['start'], r['coin']
                spans[key] = coverage(key[0], BOUNDS[r['window']][0], exits)
            check(spans == ref, 'SQL calendar mismatch')
            for w in sorted(set(r['window'] for r in rows)):
                keys = {(r['start'],r['coin']) for r in rows if r['window']==w}
                short = {k for k in keys if spans[k][0]}
                early = short & fills.keys()
                out.setdefault(['PF182','PF184'][i], {}).setdefault(w, {})[str(cost)] = {
                    'signals': len(keys), 'short_signals': len(short),
                    'fills': len(keys & fills.keys()), 'short_fills': len(early),
                    'short_with_other_exits': sum(spans[k][1]>0 for k in early),
                    'short_resized': len(early & resized),
                    'short_path_only': len(early & (a.keys() ^ b.keys())),
                }
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))

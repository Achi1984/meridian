"""Cross-day revision probes against an unchanged cycle.py."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import sqlite3


def conflicts(before, after):
    left = {t: (p, m) for t, p, m in before}
    right = {t: (p, m) for t, p, m in after}
    if len(left) != 228 or len(right) != 228 or len(left.keys() & right.keys()) != 227:
        raise ValueError('scope')
    return sorted(t for t in left.keys() & right.keys() if left[t] != right[t])


def trial(before, after, same=False):
    from inputs import cycle
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'journal.db'
        t = before[-1][0]+86400
        u = t if same else t+86400
        with closing(sqlite3.connect(path)) as db:
            first = cycle.record(db, cycle.Snapshot(before, t, verified=True), t)
            if first.status != 'observed' or first.action != 'BLOCK_NEW_ENTRIES':
                raise ValueError('setup')
        with closing(sqlite3.connect(path)) as db:
            result = cycle.record(db, cycle.Snapshot(after, u, verified=True), u)
        with closing(sqlite3.connect(path)) as db:
            keys = db.execute('SELECT boundary FROM cycles ORDER BY boundary').fetchall()
            if keys != ([(t,)] if same or result.status != 'observed' else [(t,), (u,)]):
                raise ValueError('persistence')
        if result.action != 'BLOCK_NEW_ENTRIES':
            raise ValueError('unexpected action')
        return result.status


def change(rows, i):
    copy = rows.copy()
    t, p, m = rows[i]
    copy[i] = t, p+1, m
    return copy


def run():
    for line in Path('inputs.sha256').read_text().splitlines():
        digest, name = line.split()
        if sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    with open('inputs/daily.csv') as f:
        rows = [tuple(map(int, row)) for row in list(csv.reader(f))[1:230]]
    old, new = rows[:-1], rows[1:]
    if conflicts(old, new) or trial(old, new) != 'observed':
        raise ValueError('unchanged')
    if trial(old, change(old, 1), same=True) != 'conflicting_history':
        raise ValueError('same boundary')
    accepted = 0
    for i in range(227):
        edited = change(new, i)
        if conflicts(old, edited) != [new[i][0]] or old[1:] == edited[:-1]:
            raise ValueError('oracle')
        accepted += trial(old, edited) == 'observed'
    return dict(revisions=227, persisted_despite_revision=accepted, overlap_detected=227,
                unchanged_next='observed', changed_same='conflicting_history',
                blocked_second_decisions=229, cross_day_integrity=accepted == 0)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))

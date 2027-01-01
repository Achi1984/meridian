"""Local support for WT240 on Linux. No network, orders or service control."""
import argparse
import hashlib
import json
import os
from contextlib import closing, contextmanager
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

BAR = 900_000
RESERVE = 1 << 30
COLUMNS = {
    'heartbeat': ['session', 'ms', 'exchange_ms'],
    'events': ['t', 'rx', 'd', 'price', 'qty', 'session', 'raw'],
    'log': ['session', 'ms', 'kind', 'detail'],
}


@contextmanager
def reader(path, immutable=False):
    uri = path.resolve().as_uri() + '?mode=ro' + ('&immutable=1' if immutable else '')
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name, fields in COLUMNS.items():
            if name not in tables or [r[1] for r in db.execute(f'PRAGMA table_info({name})')] != fields:
                raise ValueError(f'wrong WT240 table: {name}')
        yield db


def health(path, now_ms=None, reserve=RESERVE):
    """Inspect one WAL snapshot back to the start of the preceding full UTC bar."""
    if reserve < 0:
        raise ValueError('negative reserve')
    issues = []
    with reader(path) as db:
        stream = db.execute('SELECT session,ms,exchange_ms FROM heartbeat ORDER BY rowid DESC')
        last = next(stream, None)
        now = time.time_ns() // 1_000_000 if now_ms is None else now_ms
        age = start = gap = None
        if last is None:
            issues.append('empty')
        else:
            age = now - last[1]
            if not 0 <= age <= 3000:
                issues.append('stale_or_future')
            start = last[1] // BAR * BAR - BAR
            previous = last
            for row in stream:
                if not (row[0] == previous[0] and 0 < previous[1]-row[1] <= 3000
                        and 0 < previous[2]-row[2] <= 3000):
                    gap = [row[1], previous[1]]
                    issues.append('gap')
                    break
                if row[1] <= start:
                    break
                previous = row
            else:
                issues.append('insufficient_history')
    free = shutil.disk_usage(path).free
    if free < reserve:
        issues.append('low_space')
    return dict(ok=not issues, issues=issues, age_ms=age, start_ms=start,
                last_ms=last[1] if last else None, gap_ms=gap, free_bytes=free)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def standalone(path):
    for suffix in ('-wal', '-shm', '-journal', '.lock'):
        if os.path.lexists(str(path) + suffix):
            raise FileExistsError(f'not standalone: {path}{suffix}')


def verify(path, expected):
    standalone(path)
    if digest(path) != expected:
        raise ValueError('SHA-256 mismatch')
    with reader(path, immutable=True) as db:
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise ValueError('SQLite integrity check failed')
        counts = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in COLUMNS}
    return dict(sha256=expected, rows=counts, bytes=path.stat().st_size)


@contextmanager
def staged(target, needed, reserve):
    """Only publish a complete snapshot, with atomic no-clobber on a local FS."""
    if os.path.lexists(target):
        raise FileExistsError(str(target))
    standalone(target)
    if reserve < 0 or shutil.disk_usage(target.parent).free < needed + reserve:
        raise OSError('insufficient space for snapshot plus reserve')
    with tempfile.TemporaryDirectory(prefix='.wt270-', dir=target.parent) as tmp:
        path = Path(tmp) / 'snapshot.db'
        path.touch(mode=0o600)
        yield path
        with path.open('rb') as f:
            os.fsync(f.fileno())
        standalone(target)
        os.link(path, target)
        fd = os.open(target.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def check_target(source, target):
    """Reject SQLite companion names, even if a companion is currently absent."""
    for path in (source.resolve(), source.absolute()):
        if str(target.resolve()) in {str(path) + suffix for suffix in
                                     ('', '-wal', '-shm', '-journal', '.lock')}:
            raise FileExistsError(str(target))


def backup(source, target, reserve=RESERVE):
    check_target(source, target)
    with reader(source) as src:
        pages = src.execute('PRAGMA page_count').fetchone()[0]
        size = src.execute('PRAGMA page_size').fetchone()[0]
        with staged(target, pages * size, reserve) as path:
            with closing(sqlite3.connect(path)) as dst:
                src.backup(dst, pages=512)
                src.rollback()  # Release the WAL reader before checking the whole copy.
                if dst.execute('PRAGMA journal_mode=DELETE').fetchone()[0] != 'delete':
                    raise RuntimeError('could not seal snapshot')
            result = verify(path, digest(path))
    return result


def restore(source, target, expected, reserve=RESERVE):
    check_target(source, target)
    standalone(source)
    with staged(target, source.stat().st_size, reserve) as path:
        shutil.copyfile(source, path)
        result = verify(path, expected)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for task in ('health', 'backup', 'verify', 'restore'):
        cmd = commands.add_parser(task)
        cmd.add_argument('source', type=Path)
        if task in ('backup', 'restore'):
            cmd.add_argument('target', type=Path)
        if task in ('verify', 'restore'):
            cmd.add_argument('sha256')
        if task != 'verify':
            cmd.add_argument('--reserve-bytes', type=int, default=RESERVE)
    a = parser.parse_args()
    try:
        if a.action == 'health':
            result = health(a.source, reserve=a.reserve_bytes)
        elif a.action == 'verify':
            result = verify(a.source, a.sha256)
        elif a.action == 'backup':
            result = backup(a.source, a.target, a.reserve_bytes)
        else:
            result = restore(a.source, a.target, a.sha256, a.reserve_bytes)
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
        print(json.dumps(dict(ok=False, error=str(exc))))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('ok', True) else 1


if __name__ == '__main__':
    raise SystemExit(main())

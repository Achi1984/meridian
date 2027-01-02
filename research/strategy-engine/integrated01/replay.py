"""Reproduce the registered #3981 offline audit using local archives only."""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

from cycle import DAY, WINDOW, Snapshot, decide, record

ROOT = Path(__file__).resolve().parent
EPOCH = date(1970, 1, 1)
START, END = date(2023, 11, 1), date(2026, 12, 1)
MANIFEST = 'e8ce0edb603cd15f0c9babe7e3fee222c5a9577585ae4ac7daba4678e5e6e22c'
PANEL = '84bdc1531f143a1e879e47dced288498dd8cb85d80925b6794c07cce3ed518dc'
PRICE = re.compile(rb'([0-9]+)\.([0-9]{2})0{6}')
VOLUME = re.compile(rb'[0-9]+\.[0-9]{8}')


def verified(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"source mismatch: {path.name}")


def cents(raw):
    match = PRICE.fullmatch(raw)
    if not match:
        raise ValueError("invalid cent precision")
    return int(match[1]) * 100 + int(match[2])


def minute(line, start, unit):
    f = line.rstrip(b'\r\n').split(b',')
    if len(f) != 12 or f[0] != str(start).encode() or f[6] != str(start + 60*unit - 1).encode():
        raise ValueError("minute boundary")
    o, h, low, c = map(cents, f[1:5])
    if not (0 < low <= min(o, c) <= max(o, c) <= h):
        raise ValueError("OHLC")
    if not VOLUME.fullmatch(f[5]) or not f[8].isdigit():
        raise ValueError("volume or count")
    if int(f[8]) == 0 or int(f[5].replace(b'.', b'')) == 0:
        raise ValueError("no trades")
    return c


def load(cache):
    manifest = ROOT / 'archives.sha256'
    verified(manifest, MANIFEST)
    day, rows = START, []
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        if name != f'BTCUSDT-1m-{day:%Y-%m}.zip':
            raise ValueError("monthly sequence")
        path = cache / name
        verified(path, digest)
        unit = 1000000 if day.year >= 2025 else 1000
        stop = (day + timedelta(days=32)).replace(day=1)
        with ZipFile(path) as archive:
            if archive.namelist() != [path.stem + '.csv']:
                raise ValueError("archive members")
            with archive.open(path.stem + '.csv') as stream:
                while day < stop:
                    stamp = (day - EPOCH).days * DAY
                    for i in range(1440):
                        try:
                            close = minute(stream.readline(), (stamp + i*60)*unit, unit)
                        except ValueError as exc:
                            raise ValueError(f"{day} minute {i}: {exc}") from exc
                    rows.append((stamp, close, 1440))
                    day += timedelta(days=1)
                if stream.readline():
                    raise ValueError("unexpected extra minute")
    if day != END:
        raise ValueError("incomplete period")
    return rows


def references(panel):
    verified(panel, PANEL)
    with panel.open() as stream:
        return {r['week']: r['phase'] for r in csv.DictReader(stream) if r['phase']}


def windows(rows):
    for i in range(WINDOW, len(rows) + 1):
        boundary = rows[i-1][0] + DAY
        # Nominal close availability only, never evidence of receipt time.
        yield Snapshot(rows[i-WINDOW:i], boundary, verified=True), boundary


def replay(rows, expected):
    counts, matches, changes = Counter(), {}, 0
    prev = None
    db = sqlite3.connect(':memory:')
    try:
        for snap, ts in windows(rows):
            day = (EPOCH + timedelta(days=ts//DAY)).isoformat()
            result = record(db, snap, ts)
            if result.status != 'observed' or result.action != 'BLOCK_NEW_ENTRIES':
                raise ValueError(day)
            if day in expected:
                matches[day] = result.base
            counts[result.phase] += 1
            changes += int(prev is not None and prev != result.phase)
            prev = result.phase
        if len(expected) != 63 or matches != expected:
            raise ValueError("ME mismatch")
        for snap, ts in windows(rows):
            if record(db, snap, ts) != decide(snap, ts):
                raise ValueError("non-idempotent cycle")
        n = db.execute('SELECT count(*) FROM cycles').fetchone()[0]
        if n != len(rows)-WINDOW+1:
            raise ValueError("unexpected record count")
    finally:
        db.close()
    return dict(days=len(rows), minutes=1440*len(rows), cycles=n,
                phases=dict(counts), transitions=changes, me_matches=len(matches),
                start=(START+timedelta(days=WINDOW)).isoformat(), end=END.isoformat(),
                orders=0, performance=None)


def fixtures():
    daily, weeks = ROOT/'daily.csv', ROOT/'weeks.csv'
    verified(daily, '9b707c7b119e8ff1bff6c26c0dcf55690ee982783a63acf8eaa27bbde4cc98ae')
    verified(weeks, '2d5de918b8d62f6663eb3e15a6f54b3054915c4fc0ef1d614513a28fdca038cf')
    with daily.open() as stream:
        rows = [tuple(map(int, row)) for row in list(csv.reader(stream))[1:]]
    with weeks.open() as stream:
        expected = dict(list(csv.reader(stream))[1:])
    return rows, expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--panel', type=Path)
    args = parser.parse_args()
    rows, expected = fixtures()
    if args.cache and load(args.cache) != rows:
        raise ValueError("archive reconstruction differs")
    if args.panel and references(args.panel) != expected:
        raise ValueError("weekly reference differs")
    print(json.dumps(replay(rows, expected), sort_keys=True, indent=2))

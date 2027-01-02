"""Offline QF200 clock audit. Run from this directory inside research/strategy-engine."""
from datetime import datetime, UTC, timedelta
from pathlib import Path
from hashlib import sha256
from itertools import product
import sys
import json
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'qf181'))
import release

DIGEST = '5479218f7224afdace64bded38ff97796b91d57c14a49db06ff77e076247d68a'
ARMS = ['ALGO-120', 'ALGO-240', 'WLD']
START = datetime(2027, 1, 4, tzinfo=UTC)
END = START + timedelta(days=7)
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def ms(date):
    return (date - EPOCH) // timedelta(milliseconds=1)


def extract(path):
    if sha256(Path(path).read_bytes()).hexdigest() != DIGEST:
        raise ValueError('artifact')
    with zipfile.ZipFile(path) as z:
        a = json.loads(z.read('qf200.json'))
    return dict(marks=a['journal_progress'], cutoff=a['cutoff'],
                begin=a['exit_window']['begin'], end=a['exit_window']['end'],
                weeks={k: v['journal_week_complete'] for k, v in a['forward_entry_weeks'].items()},
                clocks=[[c['start'], [b[2] for b in c['blockers']], c['release'],
                         c['entry_known'], c['exit_known']] for c in a['cases']])


def journal(begin, end, marks):
    return release.report([], {}, marks, [], dict(begin=begin, end=end, pins={}),
                          dict(pins={}, phases={}))['forward_entry_weeks']


def verify(a):
    marks = a['marks']
    if set(marks) != set(ARMS) or min(a['end'], *marks.values()) != a['cutoff']:
        raise ValueError('progress')
    if a['weeks'] != {'2026-12-28': False} or a['end'] >= ms(START):
        raise ValueError('unexpected snapshot')
    rows = journal(a['begin'], a['end'], marks)
    if {k: v['journal_week_complete'] for k, v in rows.items()} != a['weeks']:
        raise ValueError('snapshot replay')
    for start, blockers, freed, received, closed in a['clocks']:
        if not blockers or None in blockers or max(blockers) != freed or not start <= freed < received < closed:
            raise ValueError('release clock')
    passed = short = 0
    for offsets in product((-1, 0, 1), repeat=4):
        times = [END + timedelta(milliseconds=i) for i in offsets]
        expected = all(t.date() >= END.date() for t in times)
        for begin in (ms(START), ms(START)+1):
            rows = journal(begin, ms(times[-1]), dict(zip(ARMS, map(ms, times))))
            row = rows['2027-01-04']
            if (row['journal_week_complete'] != expected or row['eligible_effect'] is not None
                    or rows['2026-12-28']['journal_week_complete']):
                raise ValueError(offsets)
            passed += 1
            short += int(expected and begin > ms(START))
    return dict(last_common_utc=(EPOCH + timedelta(milliseconds=a['cutoff'])).isoformat(),
                first_possible_end=END.isoformat(), historical_releases=len(a['clocks']),
                forward_complete=0, clock_checks=passed, journal_complete_with_short_book_window=short)


if __name__ == '__main__':
    data = json.loads(Path('snapshot.json').read_text())
    if len(sys.argv) > 1 and extract(sys.argv[1]) != data:
        raise ValueError('snapshot mismatch')
    print(json.dumps(verify(data), indent=2))

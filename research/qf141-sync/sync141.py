"""Synchronise QF81-triggered books with the exact selected model sample."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / p) for p in ('qf91', 'qf111')]
from events import ARMS, MIN, choose
from quotes import SPEC, _quote

FORWARD = 1798761600000


def probe(rows, source, slot, known, arm, side, contracts):
    if (not source or type(slot) is not int or slot % MIN or type(known) is not int
            or not slot <= known < slot+MIN or type(contracts) is not int
            or contracts <= 0 or type(side) is not int or side not in (-1, 1)):
        return dict(status='invalid_input')
    group = [r for r in rows if r.get('source') == source and r.get('trigger') == slot]
    if not group:
        return dict(status='missing_trigger')
    if any(type(r.get('start')) is not int for r in group):
        return dict(status='invalid_start')
    first = min(group, key=lambda r:r['start'])
    if any(r['start'] == first['start'] and r != first for r in group):
        return dict(status='conflict')
    if first.get('ms') != slot or not slot <= first['start'] < slot+MIN:
        return dict(status='wrong_minute')
    try:
        book = first['obs'][SPEC[arm][0]+':book']
        if type(book['request']) is not int or book['request'] <= known:
            return dict(status='not_after')
    except (KeyError, TypeError):
        return dict(status='missing_book')
    return _quote([first], arm, side, contracts, known, True)


def read_zip(path, digest, member):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('digest mismatch')
    with zipfile.ZipFile(path) as z:
        if member not in z.namelist() and member == 'exit-books.jsonl':
            return b''
        if z.getinfo(member).file_size > 8*1024*1024:
            raise ValueError('oversize')
        return z.read(member)


def inputs(folder):
    manifest = json.loads((HERE/'manifest.json').read_text())
    report = json.loads(read_zip(folder/'q131.zip', manifest['audit'][2], 'audit.json'))
    rows, books = [], []
    for run, _, digest in manifest['runs']:
        for name, target in [('shadow.jsonl',rows), ('exit-books.jsonl',books)]:
            for line in read_zip(folder/f'r{run}.zip', digest, name).splitlines():
                row = json.loads(line)
                if row['source'] != f'{run}-1':
                    raise ValueError('source mismatch')
                target.append(row)
    return report, rows, books


def coverage(slots, index, lo, hi, arm):
    counts, delay = Counter(), []
    for minute in range(lo, hi, MIN):
        r = slots.get(minute)
        if not r:
            counts['missing'] += 1
            continue
        model = r['arms'][arm]
        if 'gap' in model:
            counts['gap'] += 1
            continue
        rx = model['received']
        if not r['start'] <= rx < minute+MIN or not minute <= model['mark_ms'] <= rx:
            raise ValueError('invalid model clock')
        src = r['source']
        pair = [probe(index[src,minute], src, minute, rx, arm, s, 1) for s in (1,-1)]
        status = next((p['status'] for p in pair if p['status'] != 'quoted'), 'quoted')
        counts[status] += 1
        if status == 'quoted':
            delay.append(pair[0]['delay_ms'])
    return dict(minutes=dict(counts), median_ms=median(delay) if delay else None,
                max_ms=max(delay,default=None))


def check(e, slots, index, positions=None):
    arm, rx = e['arm'], e['model_seen']
    slot = rx//MIN*MIN
    out = dict(phase=e['phase'], arm=arm, bar=e['bar'], model_seen=rx,
               position_side=e['position_side'], selection=e['selection'], delta=None)
    row = slots.get(slot)
    if not row:
        return dict(out, status='missing_model')
    model = row['arms'][arm]
    if (model.get('received') != rx or not any(
            x['action']=='exit' and x['at']==e['bar'] and x['side']==e['position_side']
            and x['provisional'] for x in model.get('events', []))):
        return dict(out, status='signal_mismatch')
    src = out['source'] = row['source']
    if e['selection'] != 'first':
        return dict(out, status=e['selection'])
    ref = e['windows']['journal']['strict']
    size = out['contracts'] = ref['early'].get('contracts')
    if not size:
        return dict(out, status=ref['status'])
    q = out['early'] = probe(index[src,slot], src, slot, rx, arm, e['position_side'], size)
    if q['status'] != 'quoted':
        return dict(out, status=q['status'])
    if ref['status'] != 'paired':
        return dict(out, status='upstream_'+ref['status'])
    if q != ref['early']:
        # Identify cross-run joins without repairing the published pair.
        out['prior_sources'] = sorted(s for (s,m), rows in index.items() if m == slot and any(
            r.get('ms') == slot and _quote([r],arm,e['position_side'],size,rx,True) == ref['early']
            for r in rows))
        out['request_difference_ms'] = q['request'] - ref['early']['request']
        out['same_cash_flow'] = q['net'] == ref['early']['net']
        return dict(out, status='different_first_book')
    # The journal has no QF81 trigger. Require its original strict book,
    # including clocks, depth, fees and side, from the pinned raw data.
    late = e['journal_seen']
    if late is None and e.get('status') == 'false_alarm' and positions is not None:
        late = positions[arm,e['position_start']].get('exit_known')
    if type(late) is not int or late <= rx:
        return dict(out, status='unverified_journal_clock')
    ls = late//MIN*MIN
    sources = [s for (s,m), rows in index.items() if m == ls and any(
        r.get('ms') == ls and _quote([r],arm,e['position_side'],size,late,True) == ref['late']
        for r in rows)]
    if len(sources) != 1 or q['received'] >= late:
        return dict(out, status='unverified_journal_book')
    delta = q['net'] - ref['late']['net']
    if not isclose(delta, ref['net_delta'], abs_tol=1e-10):
        raise ValueError('cash flow mismatch')
    return dict(out, status='paired', verified_at=late, late_source=sources[0], late=ref['late'], delta=delta)


def replay(report, rows, books, positions=None):
    slots, dup = choose(rows,report['begin'],report['end'])
    if len(slots) != report['shadow_minutes']:
        raise ValueError('coverage mismatch')
    index = defaultdict(list)
    for r in books:
        index[r['source'],r['trigger']].append(r)
    phases = {}
    for phase,p in report['portfolio'].items():
        lo,hi = p['begin'],p['end']
        if not (hi <= FORWARD if phase == 'technical' else lo >= FORWARD):
            raise ValueError('phase overlap')
        phases[phase] = {a:coverage(slots,index,lo,hi,a) for a in ARMS}
    events = [check(e,slots,index,positions) for e in report['exits'] if e['provisional']]
    return dict(end=report['end'], coverage=phases, duplicates=dup, events=events,
                actual_fills=None, portfolio_return=None)


if __name__ == '__main__':
    print(json.dumps(replay(*inputs(Path(sys.argv[1]))), indent=2, allow_nan=False))

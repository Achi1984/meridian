"""ECO06–10 independent, pinned read-only interval census. No market calls."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path


def _read(file, pin, journal=False):
    data = file.read_bytes()
    if journal:
        data = data.rstrip()  # historical journal digest convention
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f'Unexpected file {file.name}')
    return data.decode('utf-8')


def verify(root, manifests):
    """Count all completed model positions. Only ALGO contributes to peak_usdt."""
    records = _read(manifests / 'events.tsv',
                    'ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    times = _read(manifests / 'times.tsv',
                  '957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43')
    scheduled = {line.split()[0] for line in times.splitlines()}
    entries, exits = {}, {}
    for line in records.splitlines():
        branch, _, name, pin = line.split()
        raw = _read(root / branch / 'events' / name, pin, journal=True)
        for event in json.loads(raw, parse_float=Decimal):
            kind = event['action']
            if kind == 'comparison':
                continue
            if name.split('-')[0] not in scheduled:
                raise ValueError('Missing timing record')
            index = (branch, event['at'])
            ledger = {'entry': entries, 'exit': exits}[kind]
            if index in ledger:
                raise ValueError('Repeated leg')
            ledger[index] = event
    if not entries or entries.keys() != exits.keys():
        raise ValueError('Unpaired journal')
    algo = []
    for key, leg in entries.items():
        branch, begin = key
        end = exits[key]['exit_time']
        if begin >= end or any(leg[k] != exits[key][k] for k in ('entry', 'qty')):
            raise ValueError('Inconsistent model position')
        algo.append((begin, end, leg['entry'] * leg['qty'], branch))

    snapshot = _read(root / 'wld.json',
                     'ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    legs = json.loads(snapshot)['accounts']['baseline']['ledger']
    wld = [(r['entry_ms'], r['exit_bar_ms'] + 1800000) for r in legs]
    # The occupancy can increase only at an entry. Testing each entry against
    # every interval handles simultaneous opens and excludes simultaneous closes.
    starts = {t for t, *_ in algo}
    max_algo = max_joint = 0
    peak = Decimal(0)
    for t in starts.union(a for a, _ in wld):
        active = [(amount, b) for a, z, amount, b in algo if a <= t < z]
        if len(active) != len({b for _, b in active}):
            raise ValueError('Concurrent positions in one ALGO branch')
        peak = max(peak, sum(amount for amount, _ in active))
        max_algo = max(max_algo, len(active))
        max_joint = max(max_joint, len(active) + sum(a <= t < z for a, z in wld))
    return dict(count=len(algo) + len(wld), unique_algo=len(starts), max_algo=max_algo,
                peak_usdt=float(peak), max_joint=max_joint,
                late_wld=sum(x['signal_observed_ms'] > x['entry_ms'] for x in legs),
                same_bar_wld=sum(x['entry_ms'] == x['exit_bar_ms'] for x in legs),
                wld_elapsed=sum(x['signal_observed_ms'] >= x['exit_bar_ms'] + 1800000 for x in legs))


if __name__ == '__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))

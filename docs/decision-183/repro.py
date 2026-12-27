"""Read-only input checks for M19.183. Never imports the trading project."""
from pathlib import Path
import csv
import hashlib
import io
import json
import sys
import zipfile

START, MID, STOP = 1640995200000, 1704067200000, 1796083200000
Q = 900000
MANIFEST = '38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690'


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def times(path):
    with zipfile.ZipFile(path) as z:
        name, = z.namelist()
        with z.open(name) as raw:
            for row in csv.reader(io.TextIOWrapper(raw, encoding='utf-8-sig')):
                if row[0] not in ('open_time', 'calc_time'):
                    yield int(row[0])


def audit(root, code, pins):
    manifest = root/'archive_manifest.json'
    check(digest(manifest) == MANIFEST, 'wrong archive')
    index = json.loads(manifest.read_bytes())
    check(index['cutoff_exclusive_ms'] == STOP, 'cutoff')
    paths = {}
    for item in index['files']:
        p = root/item['source']
        check(item['last_ms'] < STOP and digest(p) == item['extract_sha256'], p)
        paths[item['source']] = p
    check(len(paths) == 577, 'file count')
    check(digest(pins) == '69026afc4f9df96377ce427e8c6b2427d242d0a38d15d6d59f856da275a0d3fd', 'wrong pins')
    lines = pins.read_text().splitlines()
    for line in lines:
        sha, name = line.split()
        check(sha == digest(code/name), name)
    check(len(lines) == 50, 'code count')
    print('files', len(paths), 'code', len(lines))
    early = list(range(START, MID, Q))
    later = list(range(MID, STOP, Q))
    for coin in ('ADA', 'DOGE', 'ETH', 'SOL', 'XRP'):
        bars, funding = [], []
        for p in paths.values():
            if p.name.removeprefix('perp-').startswith(coin+'USDT-15m-'):
                bars.extend(times(p))
            if p.name.startswith(coin+'USDT-fundingRate-'):
                funding.extend(times(p))
        check(sorted(bars) == early, coin+' early')
        check(len(set(funding)) == len(funding) and START <= min(funding) <= max(funding) < MID, coin)
        folder = 'm193' if coin == 'ETH' else 'm195transfer'
        print(coin, 'peer NPZ', folder+'/'+coin+'_perp.npz' in paths)
        data = json.loads(paths[folder+'/'+coin+'.json'].read_bytes())
        check([r['time'] for r in data['bars']] == later, coin+' later')
        check(sorted(map(int, data['rates'])) == later[::32], coin+' funding')
        print(coin, len(bars), len(funding), len(later), len(data['rates']))
    for coin in ('BTC', 'ETH'):
        daily = sorted(t for n,p in paths.items() if n.startswith('m19185/phase/'+coin) for t in times(p))
        check(daily == early[::96], coin+' phase')
        print(coin, 'phase', len(daily))
    starts = []
    for n,p in paths.items():
        if n.startswith('m195/paths/'):
            start = int(p.stem)
            check([b['time'] for b in json.loads(p.read_bytes())] ==
                  list(range(start, start+721*60000, 60000)), n)
            starts.append(start)
    print('ALGO paths',len(starts),'before 2024',sum(t < MID for t in starts))
    for name in ('m198out/signals.csv','m198out/accounts.csv','m198final/coverage.csv'):
        print('in manifest', name, name in paths)
    print('INPUT AUDIT ONLY / NO APPROVAL')


if __name__ == '__main__':
    audit(*map(Path,sys.argv[1:]))

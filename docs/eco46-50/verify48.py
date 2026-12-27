"""ECO48 independent offline replay. Run with path to the ECO35 raw tarballs.
Uses only existing paper stops and original OKX files, no inferred actual fills.
"""
import json
import sys
import tarfile
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYM = 'WLD-USDT-SWAP'
DELAYS = (100, 500, 1000, 3000)


def require(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent WLD evidence')


def checked(path, expected):
    require(sha256(path.read_bytes()).hexdigest() == expected)
    return path


def day(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).date().isoformat()


def first_trade(row, files):
    start = row['exit_bar_ms']
    end = start + 1800000
    side = row['side']
    price = row['entry_fill'] * (1 - D('0.02') * side)
    # Daily trade archives roll at midnight UTC+8.
    path = ROOT / 'tape40' / f'{SYM}-trades-{day(start+28800000)}.zip'
    hits = []
    with zipfile.ZipFile(checked(path, files[path.name])) as archive:
        name, = archive.namelist()
        with archive.open(name) as stream:
            require(next(stream).strip() == b'instrument_name,trade_id,side,price,size,created_time,source')
            for line in stream:
                instrument, _, _, px, _, ts, _ = line.split(b',')
                t = int(ts)
                if start <= t < end:
                    require(instrument == SYM.encode())
                    if side * (D(px.decode()) - price) <= 0:
                        hits.append(t)
    return min(hits)


def cost(book, side, qty):
    require(qty > 0 and max(book['bids']) < min(book['asks']))
    levels = book['bids' if side == 1 else 'asks']
    total = D(0)
    for price in sorted(levels, reverse=side == 1):
        used = min(qty, levels[price])
        total += used * price
        qty -= used
        if not qty:
            return str(total)
    raise ValueError('depth exhausted')


def replay(lines, touch, side, qty):
    book = None
    prev = None
    result = {}
    for raw in lines:
        msg = json.loads(raw)
        t = int(msg['ts'])
        require(msg['instId'] == SYM)
        if prev is not None:
            require(prev <= t)
            if prev < t:
                for lag in DELAYS:
                    if prev > touch + lag and str(lag) not in result:
                        result[str(lag)] = {'ts': prev, 'value': cost(book, side, qty)}
                if len(result) == len(DELAYS):
                    return result
        if msg['action'] == 'snapshot':
            book = {'bids': {}, 'asks': {}}
        else:
            require(book is not None and msg['action'] == 'update')
        for key in book:
            for p, q, _ in msg[key]:
                px, size = D(p), D(q)
                require(px > 0 and size >= 0)
                if size:
                    book[key][px] = size
                else:
                    book[key].pop(px, None)
        prev = t
    raise ValueError('no successor')


def one(args):
    folder, num, row, trades, books = args
    hit = first_trade(row, trades)
    path = folder / f'{SYM}-L2orderbook-400lv-{day(hit)}.tar.gz'
    # Buffer from the latest snapshot no later than first contact.
    lines = []
    last = -1
    after = None
    with tarfile.open(checked(path, books[path.name]), 'r|gz') as archive:
        for line in archive.extractfile(archive.next()):
            t = int(line.split(b'"ts":"', 1)[1][:13])
            require(t >= last)
            last = t
            if t <= hit and b'"action":"snapshot"' in line:
                lines.clear()
            lines.append(line)
            if after is not None and t > after:
                break
            if t > hit + max(DELAYS):
                after = t
    # Fixed 100 USDT paper stake, one WLD per whole contract.
    return str(num), replay(lines, hit, row['side'], int(100 / row['entry_fill']))


def main(folder):
    journal = json.loads(checked(ROOT/'input/wld.json', 'ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e').read_text(), parse_float=D)
    require(journal['instrument'] == SYM and journal['rules']['stop_pct'] == 2)
    manifest = checked(ROOT/'l235/manifest.json', '77f88fbe4330f53e1657ba2c6f0a4b490013bfc543d1e1b7a0dd217d8556d770')
    books = {r['file']: r['sha256'] for r in json.loads(manifest.read_text())}
    hashes = checked(ROOT/'tape40.sha256', 'ed8f7a0432ea1e03b5633eabfb92d521ea92cab9938453155321aefae8db2100')
    trades = {name: h for h, name in map(str.split, hashes.read_text().splitlines())}
    items = [(folder, i, r, trades, books) for i, r in enumerate(journal['accounts']['baseline']['ledger'], 1) if r['reason'] == 'stop']
    require(len(items) == 11)
    with ProcessPoolExecutor(3) as pool:
        return dict(pool.map(one, items))


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True))

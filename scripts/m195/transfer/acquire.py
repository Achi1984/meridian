"""Public historical market inputs for the M19.46 replication."""
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

P = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(P / 'm193' / 'binance'))
from fetch import guard, DATES, names, get

SYMS = ('SOL', 'XRP', 'ADA', 'DOGE')
FIRST = 1704067200000  # 2024-01-01 UTC
END = 1797811200000    # 2026-12-21 UTC, exclusive
STEP = 900000
MARK = 1792627200000   # beginning of the frozen 60-day reference
PAGE = 300


def okjobs(d, s):
    inst = s + '-USDT-SWAP'
    for m in DATES[:35]:
        name = f'{inst}-fundingrates-{m}.zip'
        month = m.replace('-', '')
        yield d/name, (
            'https://static.okx.com/cdn/okex/traderecords/swaprates/'
            f'monthly/{month}/{name}?v=1001'
        )
    for k in range((MARK - FIRST + STEP*PAGE - 1) // (STEP*PAGE)):
        after = MARK - k*STEP*PAGE
        yield d/f'{s}-{k}', (
            'https://www.okx.com/api/v5/market/history-candles'
            f'?instId={inst}&bar=15m&after={after}&limit={PAGE}'
        )


def fetch(task):
    p, url = task
    guard()
    if p.exists():
        return True
    for attempt in range(3):
        guard()
        try:
            raw = subprocess.check_output(
                ['curl', '-fsSL', '--max-time', '25', url],
                stderr=subprocess.DEVNULL,
            )
            if p.suffix == '.zip':
                zipfile.ZipFile(io.BytesIO(raw)).close()
            else:
                d = json.loads(raw)
                if d.get('code') != '0' or not d.get('data'):
                    raise ValueError(p)
                raw = json.dumps(d['data']).encode()
        except (ValueError, subprocess.CalledProcessError, zipfile.BadZipFile):
            time.sleep(2**attempt)
            continue
        guard()
        p.write_bytes(raw)
        return True
    print('Missing', p, flush=True)
    return False


def download(folder):
    guard()
    for sub in ('cache', 'okx'):
        (folder/sub).mkdir(parents=True, exist_ok=True)
    jobs = [job for s in SYMS for job in okjobs(folder/'okx', s)]
    bj = [
        (folder, name + ext, url + ext)
        for ext in ('', '.CHECKSUM')
        for s in SYMS
        for market in ('spot', 'perp')
        for d in DATES
        for name, url in [names(s, market, d)]
    ]
    with ThreadPoolExecutor(12) as ok, ThreadPoolExecutor(9) as bn:
        tasks = [ok.submit(fetch, j) for j in jobs] + [bn.submit(get, j) for j in bj]
        count = sum(f.result() for f in tasks)
        print(count, len(tasks), flush=True)
        if count != len(tasks):
            raise RuntimeError("Incomplete download. Rerun to retry missing files.")


if __name__ == '__main__':
    download(Path(sys.argv[1]))

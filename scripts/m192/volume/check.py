"""Verify archive digests against Binance Vision CHECKSUM sidecars."""
import hashlib, json, concurrent.futures as cf, subprocess, sys
from pathlib import Path
from download import DATES,SYMBOLS,guard

def verify(job):
    guard()
    s,market,date,manifest,root=job
    freq='daily' if len(date)>7 else 'monthly'
    prefix='spot' if market=='spot' else 'futures/um'
    name=f'{s}USDT-15m-{date}.zip'
    path=root/'cache'/(market+'-'+name)
    sidecar=path.with_suffix('.zip.CHECKSUM')
    if not sidecar.exists():
        url=f'https://data.binance.vision/data/{prefix}/{freq}/klines/{s}USDT/15m/{name}.CHECKSUM'
        data=subprocess.check_output(['curl','-fsSL','--max-time','35','--retry','2',url])
        guard()
        sidecar.write_bytes(data)
    if sidecar.read_text().split()[0]!=manifest[path.name] or hashlib.sha256(path.read_bytes()).hexdigest()!=manifest[path.name]:
        raise ValueError(path)

if __name__=='__main__':
    guard()
    manifest=json.loads(Path(__file__).with_name('manifest.json').read_text())
    jobs=[(s,m,d,manifest,Path(sys.argv[1])) for s in SYMBOLS for m in ['perp','spot'] for d in DATES]
    with cf.ThreadPoolExecutor(12) as pool:
        list(pool.map(verify,jobs))
    print(len(jobs),'checksums matched')

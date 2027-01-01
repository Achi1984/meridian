from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess,gzip

def get(d):
    url='https://datasets.tardis.dev/v1/binance-futures/liquidations/'+d.replace('-','/')+'/BTCUSDT.csv.gz'
    p=Path('data')/(d+'.gz')
    p.parent.mkdir(exist_ok=True)
    if not p.exists():
        subprocess.run(['curl','-fsSL','--retry','1','--max-time','40',url,'-o',str(p)+'.tmp'],check=True)
        Path(str(p)+'.tmp').replace(p)
    gzip.decompress(p.read_bytes())
    return sha256(p.read_bytes()).hexdigest()+'  '+str(p)

if __name__=='__main__':
    dates=[f'{y}-{m:02}-01' for y in range(2024,2027) for m in range(1,13) if (y,m)<(2026,12)]
    with ThreadPoolExecutor(4) as pool:
        manifest=''.join(line+'\n' for line in pool.map(get,dates))
    pins=Path('pins.txt')
    if pins.exists() and pins.read_text()!=manifest:
        raise ValueError('revision')
    pins.write_text(manifest)

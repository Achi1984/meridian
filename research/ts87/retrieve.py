"""Public Binance USD-M snapshots. Run in this folder with a separate cache path."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import subprocess,json,sys
D=86400000
T=1788220800000
END=T+119*D
def fetch(sym,folder,funding=False):
    if sym=="GAIBUSDT": return  # Pending, no trading history
    if funding:
        path=folder/(sym+'.fund')
        query=f'fundingRate?symbol={quote(sym)}&startTime={T+98*D}&endTime={END+60000}&limit=1000'
    else:
        path=folder/(sym+'.json')
        query=f'klines?symbol={quote(sym)}&interval=1d&startTime={T}&endTime={END}&limit=150'
    if path.exists():return
    try:
        data=subprocess.check_output(['curl','-fsS','--max-time','30','https://fapi.binance.com/fapi/v1/'+query])
        rows=json.loads(data)
        if not isinstance(rows,list):raise ValueError()
        path.write_bytes(data)
        print(sym,len(rows),flush=True)
    except Exception as e:
        print(sym,'ERROR',e,flush=True)
if __name__=='__main__':
    cache=Path(sys.argv[1])
    cache.mkdir(exist_ok=True)
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(lambda s: fetch(s,cache),Path('symbols.txt').read_text().splitlines()))

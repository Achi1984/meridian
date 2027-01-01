"""Public OKX one-minute bars for the secondary WLD receipt clock only."""
from pathlib import Path
import csv,json,subprocess
from concurrent.futures import ThreadPoolExecutor

def get(ms):
    url=f'https://www.okx.com/api/v5/market/history-candles?instId=WLD-USDT-SWAP&bar=1m&after={ms+1}&limit=1'
    r=json.loads(subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','25',url]))
    b,=r['data']
    if int(b[0])!=ms or b[-1]!='1' or r['code']!='0':
        raise ValueError(ms)
    return 'WLD:'+str(ms),b

if __name__=='__main__':
    with open('../qt41-60/legs.csv') as f:
        times=[(int(r['receipt_or_log'])//60000+1)*60000 for r in csv.DictReader(f)
               if r['strategy']=='WLD' and r['leg']=='entry']
    with ThreadPoolExecutor(3) as pool:
        out=json.dumps(dict(pool.map(get,times)),sort_keys=True,indent=1)+'\n'
    path=Path('receipt.json')
    if path.exists() and path.read_text()!=out:
        raise ValueError('revised receipt data')
    path.write_text(out)

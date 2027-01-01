from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'btc02-10'))
from fetch import source,get

def pins():
    dates=[Path(x.split()[1]).stem for x in Path('../btc101-110/pins.txt').read_text().splitlines()]
    urls=[source('BTC','markPriceKlines',d[:7]) for d in dates]
    with ThreadPoolExecutor(4) as pool:
        return ''.join(h+' '+u+'\n' for (_,h),u in zip(pool.map(get,urls),urls))

if __name__=='__main__':
    out=Path('marks.txt')
    s=pins()
    if out.exists() and out.read_text()!=s:
        raise ValueError('revision')
    out.write_text(s)

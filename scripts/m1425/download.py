from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from fetch import MONTHS,fetch,ThreadPoolExecutor

if __name__=='__main__':
    Path('raw').mkdir(exist_ok=True)
    jobs=[(c,m,k) for c in ('BTC','ETH') for m in MONTHS for k in ('15m','fundingRate') if c!='BTC' or k!='15m']
    with ThreadPoolExecutor(6) as pool:
        Path('raw/manifest').write_text('\n'.join(pool.map(fetch,jobs))+'\n')

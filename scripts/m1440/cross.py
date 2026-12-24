"""Exploratory cross-samples only after the primary run."""
from archive import fetch,ThreadPoolExecutor,Path,COINS,MONTHS
from data40 import LATE,OLD

if __name__=='__main__':
    Path('raw').mkdir(exist_ok=True)
    jobs=[(c,m,k) for cs,ms in [(OLD,MONTHS),(COINS,LATE)] for c in cs for m in ms
          for k in ('15m','fundingRate')]
    with ThreadPoolExecutor(8) as pool:
        Path('raw/manifest').write_text('\n'.join(pool.map(fetch,jobs))+'\n')

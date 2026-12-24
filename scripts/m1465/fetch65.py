"""Public monthly archives for #2441 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1440'))
from archive import fetch,ThreadPoolExecutor

EXTRA='NEAR APT ARB OP SUI AAVE'.split()
MONTHS=[f'{y}-{m:02}' for y in range(2023,2027) for m in range(1,13) if (y,m)<(2026,12)]
if __name__=='__main__':
    Path('raw').mkdir(exist_ok=True)
    jobs=[('ETH',m,'15m') for m in MONTHS]
    jobs+=[(c,m,k) for c in EXTRA for m in MONTHS if m>='2025-01' for k in ('15m','fundingRate')]
    with ThreadPoolExecutor(8) as pool:
        Path('raw/manifest').write_text('\n'.join(pool.map(fetch,jobs))+'\n')

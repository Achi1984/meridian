"""Optional download of missing historical inputs. Never replace existing cache files."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

YAHOO = 'https://query2.finance.yahoo.com/v8/finance/chart/'
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id='
SOURCES = {
    'prices.parquet':'https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet',
    'btc.csv':'https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv',
    'coinbase.csv':FRED+'CBBTCUSD&coed=2026-11-30',
    'fx.csv':FRED+'DEXUSEU&coed=2026-11-30',
}
for symbol in ('ACWI','DBC','USMV','QUAL','BTC-USD','SXR8.DE','SXRV.DE','4GLD.DE'):
    start = 1388534400 if symbol.endswith('.DE') else 1356998400
    if symbol=='BTC-USD':
        start = 1410825600
    name = 'yahoo' if symbol=='BTC-USD' else symbol
    SOURCES[name+'.json'] = YAHOO+symbol+f'?period1={start}&period2=1796083200&interval=1d'


if __name__=='__main__':
    if not Path('rates.csv').exists():
        shutil.copyfile('../re7680/rates.csv','rates.csv')
    with TemporaryDirectory(dir='.') as folder:
        for name,url in SOURCES.items():
            dest = Path(name)
            if dest.exists():
                continue
            temp = Path(folder)/name
            subprocess.run(['curl','-fsSL','--retry','2','-A','Mozilla/5.0',url,'-o',str(temp)],check=True)
            temp.rename(dest)

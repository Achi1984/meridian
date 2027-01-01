import pandas as pd
from pathlib import Path
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def top():
    a=pd.read_csv('../qt541-560/full.csv',parse_dates=['start'])
    return a.query("symbol=='ALGO' and warm and cost==1").nlargest(3,'adaptive')

def files():
    days={str((t+pd.Timedelta(minutes=m)).date()) for t in top().start for m in (0,120)}
    return collect(f'daily/{k}/ALGOUSDT/ALGOUSDT-{k}-{d}.zip' for d in days for k in ('aggTrades','bookDepth'))
if __name__=='__main__':
    files()

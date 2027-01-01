from pathlib import Path
import pandas as pd
import sys
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect

def get():
    a=pd.read_csv('../btc171-180/signals.csv')
    days=sorted(set(a.loc[a.state==1,'start'].str[:10]))
    return collect('daily/aggTrades/ALGOUSDT/ALGOUSDT-aggTrades-'+d+'.zip' for d in days)
if __name__=='__main__':
    get()

from data660 import pd,Path
from risk660 import data
from tape660 import run
from sources import fetch,ThreadPoolExecutor

def audit():
    x=data().query("symbol=='ALGO' and residual<0 and cost==1")
    b=pd.read_csv('../btc231-240/events.csv',parse_dates=['start'])
    d=x.merge(b,on=['symbol','start'],validate='one_to_one').rename(columns={'vol_x':'vol'})
    if len(d)!=41:
        raise ValueError('calendar')
    days=sorted({str((t+pd.Timedelta(minutes=m)).date()) for t in d.start for m in (0,120)})
    keys=[f'daily/aggTrades/ALGOUSDT/ALGOUSDT-aggTrades-{day}.zip' for day in days]
    with ThreadPoolExecutor(5) as pool:
        f=dict(zip(keys,pool.map(fetch,keys)))
    if not all(f.values()):
        raise ValueError('missing tape')
    pin=Path('algo_pins.txt')
    text=''.join(v[1]+' '+k+'\n' for k,v in f.items())
    if pin.exists() and pin.read_text()!=text:
        raise ValueError('digest')
    pin.write_text(text)
    return run(d,{Path(k).name:v[0] for k,v in f.items()},'ALGO')

if __name__=='__main__':
    audit().to_csv('algo.csv',index=False,float_format='%.12g')

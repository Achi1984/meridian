from datetime import date,timedelta
from pathlib import Path
import subprocess, concurrent.futures, zipfile, io, csv, math


def oi(day):
    name = 'BTCUSDT-metrics-'+str(day)
    path = Path('oi', name+'.zip')
    if not path.exists():
        url = 'https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/'+path.name
        raw = subprocess.check_output(['curl','-fsSL','--max-time','20','--retry','1',url])
        path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        rows = list(csv.DictReader(io.StringIO(z.read(name+'.csv').decode())))
    matches = [r for r in rows if r['create_time']==str(day)+' 23:55:00' and r['symbol']=='BTCUSDT']
    if len(matches)!=1:
        raise ValueError(day)
    x = float(matches[0]['sum_open_interest'])
    if not 0<x<math.inf:
        raise ValueError(day)
    return x


def collect(day):
    try:
        return oi(day)
    except Exception as e:
        print(day,str(e)[:90],flush=True)


if __name__=='__main__':
    Path('oi').mkdir(exist_ok=True)
    days = [date(2021,12,25)+timedelta(weeks=j) for j in range(262)]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        values = list(pool.map(collect,days))
    print(sum(x is not None for x in values))

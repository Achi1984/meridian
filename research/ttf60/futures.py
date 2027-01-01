"""Public Binance USD-M daily bars and funding. No missing months allowed."""
import concurrent.futures, subprocess, zipfile, csv, io
from pathlib import Path
from datetime import datetime, timezone

def pull(job):
    kind,ym = job
    part = {'klines':'1d/', 'markPriceKlines':'8h/'}.get(kind,'')
    file = 'BTCUSDT-'+(part[:-1] if part else kind)+'-'+ym+'.zip'
    path = Path('data',file)
    if not path.exists():
        url = 'https://data.binance.vision/data/futures/um/'+('daily/' if len(ym)>7 else 'monthly/')+kind+'/BTCUSDT/'+part+file
        raw = subprocess.check_output(['curl','-fsSL','--max-time','25','--retry','1',url])
        path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        rows = csv.reader(io.StringIO(z.read(file[:-3]+'csv').decode()))
        return [(int(r[0]),float(r[1]),float(r[4] if part else r[2])) for r in rows if r[0].isdigit()]

if __name__=='__main__':
    Path('data').mkdir(exist_ok=True)
    for kind in ['fundingRate','klines','markPriceKlines']:
        jobs = [(kind,f'{y}-{m:02d}') for y in range(2022,2027) for m in range(1,13)]
        if kind!='fundingRate':
            jobs = jobs[:-1]+[(kind,f'2026-12-{day:02d}') for day in range(1,32)]
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            rows = sum(pool.map(pull,jobs),[])
        if kind=='markPriceKlines':
            seen = {t for t,_,_ in rows}
            for day in ['2022-07-31','2022-10-02','2023-02-24','2026-06-29']:
                rows.extend(r for r in pull((kind,day)) if r[0] not in seen)
            rows.sort()
        print(kind,len(rows),rows[:2],rows[-2:],flush=True)
        with open('data/'+kind+'.csv','w') as f:
            csv.writer(f,lineterminator='\n').writerows(rows)

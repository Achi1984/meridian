import ast, concurrent.futures, csv, io, math, subprocess, zipfile
from pathlib import Path
from datetime import date, timedelta, timezone, datetime

WEEKS = list(csv.DictReader(Path('../ttf90/weekly.csv').read_text().splitlines()))
LAST = date(2026,12,31)


def required():
    jobs = set()
    for row in WEEKS:
        m = date.fromisoformat(row['monday'])
        for k in ast.literal_eval(row['w']):
            for j in range(7 if k=='BTC' else 1):
                day = m+timedelta(days=j)
                if day<=LAST:
                    for delay in (2,9):
                        jobs.add((k,day-timedelta(days=delay)))
    return sorted(jobs)


def load(job):
    k,day = job
    symbol = k+'USDT'
    metrics = isinstance(day,date)
    kind = 'metrics' if metrics else 'fundingRate'
    name = f'{symbol}-{kind}-{day}'
    path = Path('oi' if metrics else 'data',name+'.zip')
    if not path.exists():
        freq = 'daily' if metrics else 'monthly'
        url = f'https://data.binance.vision/data/futures/um/{freq}/{kind}/{symbol}/{name}.zip'
        raw = subprocess.check_output(['curl','-fsSL','--max-time','25','--retry','1',url])
        path.write_bytes(raw)
    with zipfile.ZipFile(path) as z:
        rows = list(csv.DictReader(io.StringIO(z.read(name+'.csv').decode())))
    if not metrics:
        return rows
    a = [float(r['sum_open_interest']) for r in rows if r['symbol']==symbol and r['create_time']==str(day)+' 23:55:00']
    if len(a)!=1 or not 0<a[0]<math.inf:
        raise ValueError(job)
    return a[0]


def months(jobs):
    return sorted({(k,str(day-timedelta(days=j))[:7]) for k,day in jobs for j in range(7)})


def check(job):
    try:
        load(job)
        return True
    except Exception as e:
        print(job,str(e)[:120],flush=True)
        return False


if __name__=='__main__':
    jobs = required()
    jobs = months(jobs)+jobs
    print(len(jobs),flush=True)
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        print(sum(pool.map(check,jobs)))


def series():
    jobs = required()
    oi = {}
    errors = []
    for job in jobs:
        try:
            oi[job] = load(job)
        except Exception as exc:
            errors.append(str((job,str(exc))))
    rates = {}
    for job in months(jobs):
        k,month = job
        for row in load(job):
            t = int(row['calc_time'])
            rate = float(row['last_funding_rate'])
            step = int(row['funding_interval_hours'])
            hour,offset = divmod(t,3600000)
            if (k,hour) in rates or not math.isfinite(rate) or offset>=60000 or step<=0:
                raise ValueError((job,row))
            rates[k,hour] = (step,rate)
    out = {}
    for row in WEEKS:
        m = date.fromisoformat(row['monday'])
        for k in ast.literal_eval(row['w']):
            for j in range(7 if k=='BTC' else 1):
                day = m+timedelta(days=j)
                if day>LAST:
                    continue
                cutoff = day-timedelta(days=2)
                start = (cutoff-timedelta(days=6)-date(1970,1,1)).days*24
                # Every settlement must be present. All BTC and selected alt windows use 8h slots.
                slots = [rates.get((k,h)) for h in range(start,start+168,8)]
                if not all(x and x[0]==8 for x in slots):
                    raise ValueError(('funding calendar',k,day))
                if (k,cutoff) in oi and (k,cutoff-timedelta(days=7)) in oi:
                    out[k,day] = (sum(x[1] for x in slots),oi[k,cutoff]/oi[k,cutoff-timedelta(days=7)]-1)
    return out,errors

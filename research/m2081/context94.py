"""M20.94–95. Retrospective as-of diagnostics only, never a gate."""
import csv, io, math, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import median
from zipfile import ZipFile

END = 1796083200000
MIN = 60000
HASH = 'd078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395'
JOURNAL = 'fe6f51a88fa10d3c5017a8bff12fd156d81bd492ca845b84946d15ff9e655e94'

def day(t):
    if not 0<=t<END:
        raise ValueError('outside historical sample')
    return datetime.fromtimestamp(t/1000,timezone.utc).date()

def prior_rate(rates,t):
    day(t)
    k=max((u for u in rates if t-481*MIN <= u <= t-MIN),default=None)
    if k is None or not math.isfinite(rates[k]):
        return None,None
    return k, rates[k]*1e4

def prior_oi(points,t):
    day(t)
    a,b=points.get(t-65*MIN),points.get(t-5*MIN)
    if a is None or b is None or not 0<a<math.inf or not 0<b<math.inf:
        return None
    return (b/a-1)*100

def prior_qqq(returns,t):
    return returns.get(day(t)-timedelta(days=1))

def nasdaq(path):
    import pyarrow.parquet as pq
    if sha256(path.read_bytes()).hexdigest()!=HASH:
        raise ValueError('prices snapshot')
    rows=pq.read_table(path,columns=['date','close'],filters=[
        ('date','>=',datetime(2022,1,1)),('date','<=',datetime(2026,11,30)),('ticker','=','QQQ')]).to_pylist()
    out={}
    prev=None
    for r in sorted(rows,key=lambda x:x['date']):
        d,p=r['date'].date(),r['close']
        if not 0<p<math.inf or d in out:
            raise ValueError('QQQ close')
        if prev is not None:
            out[d]=(p/prev-1)*100
        prev=p
    return out

@lru_cache(None)
def archive(root,s,d):
    for sub in ('m194ctx','m199transfer','m198peer','m19170'):
        if sub=='m194ctx' and s!='ALGO':
            continue
        name=('' if sub=='m194ctx' else s+'USDT-')+'metrics-'+d.isoformat()+'.zip'
        p=root/sub/name
        check=p.with_suffix('.sha256')
        if not (p.exists() and check.exists()):
            continue
        data=p.read_bytes()
        if sha256(data).hexdigest()!=check.read_text().split()[0]:
            raise ValueError('OI digest')
        out={}
        with ZipFile(io.BytesIO(data)) as z:
            fn,=z.namelist()
            for row in csv.DictReader(io.StringIO(z.read(fn).decode('utf-8-sig'))):
                dt=datetime.fromisoformat(row['create_time'])
                if dt.tzinfo is None:
                    dt=dt.replace(tzinfo=timezone.utc)
                t=int(dt.timestamp()*1000)
                if dt.microsecond or day(t)!=d or t in out or row['symbol']!=s+'USDT':
                    raise ValueError('OI observation')
                try:
                    out[t]=float(row['sum_open_interest'])
                except (TypeError,ValueError):
                    continue
        return out
    return {}

def diagnose(root,path,prices):
    import risk51
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=JOURNAL:
        raise ValueError('wrong journal')
    q=nasdaq(prices)
    trades=defaultdict(float)
    for r in csv.DictReader(raw.decode().splitlines()):
        if r['base']=='183_half':
            t=int(r['entry'])
            day(t)
            trades[r['era'],int(r['bp']),r['sleeve'],r['symbol'],t]+=float(r['pnl'])
    rows=defaultdict(list)
    for (era,bp,sleeve,s,t),pnl in trades.items():
        _,rates=risk51.market(root,era,s)
        u,rate=prior_rate(rates,t)
        stamps=[t-65*MIN,t-5*MIN]
        oi=prior_oi({k:archive(root,s,day(k)).get(k) for k in stamps},t)
        for label,value in [('funding_bp',rate),('oi_1h_pct',oi),('qqq_prev_day_pct',prior_qqq(q,t))]:
            rows[era,bp,sleeve,label,'win' if pnl>0 else 'loss' if pnl<0 else 'flat'].append(value)
    for key,vals in sorted(rows.items()):
        ok=[x for x in vals if x is not None]
        yield (*key,len(vals),len(ok),len(vals)-len(ok),round(median(ok),6) if ok else '')

if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('era bp sleeve feature result entries available missing median'.split())
    out.writerows(diagnose(*map(Path,sys.argv[1:])))

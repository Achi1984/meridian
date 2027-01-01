"""Reconcile the published 7 bp journals without external data."""
import csv, json, math, hashlib
from datetime import date,timedelta
from pathlib import Path


def audit():
    report = json.loads(Path('results.json').read_text())
    for name,digest in report['hashes'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
    with open('trades.csv') as file:
        ledger = list(csv.DictReader(file))
    with open('daily.csv') as file:
        days = list(csv.DictReader(file))
    if len(days)!=1826:
        raise ValueError('calendar')
    for panel in ['original','transfer']:
        for stage in ['accel','flow','accum']:
            block = report[panel][stage]
            trades = [r for r in ledger if r['panel']==panel and r['stage']==stage]
            if len(trades)!=block['n'] or sum(bool(r['breakout_day']) and int(r['pre'])==1 for r in trades)!=block['hits']:
                raise ValueError('sample')
            free = date(2022,1,1)
            for r in trades:
                dt = date.fromisoformat(r['day'])
                if dt<free or dt>date(2026,12,23):
                    raise ValueError('overlap')
                free = dt+timedelta(days=7)
                if stage=='accum' and not (float(r['score'])>0 and float(r['ratio'])>1 and
                        float(r['share'])>.5 and float(r['width'])<float(r['previous']) and int(r['pre'])):
                    raise ValueError('filter')
            for kind in ['coin','btc']:
                v = 1000.
                for r in trades:
                    factor = float(r['exit'])/float(r['entry']) if kind=='coin' else 1+float(r['btc'])
                    v *= factor*.9993/1.0007
                high,dd = 1000.,0.
                for j,row in enumerate(days):
                    if row['date']!=str(date(2022,1,1)+timedelta(days=j)):
                        raise ValueError('date')
                    x = float(row[panel+'_'+stage+'_'+kind])
                    high = max(high,x)
                    dd = min(dd,x/high-1)
                result = block['bp7_lag0'][kind]
                if abs(x-v)>1e-5 or round(v,2)!=result['end'] or round(dd*100,3)!=result['dd_pct']:
                    raise ValueError((panel,stage,kind))
    print('OK',len(ledger),'entries and 12 equity paths')


if __name__=='__main__':
    audit()

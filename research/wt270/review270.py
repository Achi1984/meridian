"""Loss attribution by account dollars on the original equity path."""
import csv,json,math,statistics
from datetime import datetime,timezone
from pathlib import Path
from loss270 import fixture,ms,ROOT

def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()

def write(name,rows):
    with open(name,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def details():
    records=json.loads(Path('loss.json').read_text())['trades']
    with (ROOT/'wt240/trades.csv').open() as f:
        returns=list(csv.DictReader(f))
    equity=150.
    rows=[]
    for r,old,row in zip(records,fixture(),returns,strict=True):
        assert r['match'] and all(r[k]==v for k,v in old.items())
        assert ms(row['entry_utc'])==r['t']
        net=float(row['net'])
        costs=equity*(net-float(row['double']))
        move=.025 if r['status']=='tp' else -.015
        gross=equity*move*2/3
        assert abs(costs-equity*2/3*.0007*(2+r['d']*move))<1e-10
        funding=equity*net-gross+costs
        rows.append(dict(entry=utc(r['t']),direction='long' if r['d']==1 else 'short',
                         status=r['status'],first_contact=utc(r['hit_ms']),
                         minutes=(r['hit_ms']-r['t'])/60000,
                         favorable_pct=100*r['mfe'],adverse_pct=100*r['mae'],
                         gross=gross,funding_pnl=funding,costs=costs,net=net*equity,
                         transaction_count=r['count']))
        equity*=1+net
        assert abs(float(row['equity'])-equity)<1e-9
    return rows

if __name__=='__main__':
    rows=details()
    write('contacts.csv',rows)
    for subset in [rows,[r for r in rows if r['status']=='sl'],[r for r in rows if r['status']=='tp']]:
        print(len(subset),{k:sum(r[k] for r in subset) for k in ('gross','funding_pnl','costs','net')})
        print('median',[(k,statistics.median(r[k] for r in subset)) for k in ('minutes','favorable_pct','adverse_pct')])

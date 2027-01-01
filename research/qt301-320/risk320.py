"""QT301–320. Compare rising BTC OI with an identical unfiltered schedule."""
import csv
from math import isclose,fsum
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qt281-300'))
from wallet300 import align,account,write


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def samples(events,oi,port):
    by={r['date']:r for r in oi}
    if len(by)!=len(oi) or set(by)!={r['date'] for r in events}:
        raise ValueError('calendar mismatch')
    valid=[]
    for event in events:
        obs=by[event['date']]
        if any(event[k]!=obs[k] for k in ('side','reason')):
            raise ValueError('event mismatch')
        if obs['rising'] not in ('0','1'):
            raise ValueError('unknown OI, paired review required')
        valid.append(dict(event,confirmed=obs['rising']))
    # Only the OI condition is used. Never intersect with the old taker flag.
    data=[dict(r,confirmed=by[r['date']]['rising']) for r in port]
    return align(valid,data)


def run():
    old=Path('../btc81-90')
    new=Path('../btc91-100')
    data=samples(read(old/'events90.csv'),read(new/'signals.csv'),read(old/'portfolios.csv'))
    ref=read(new/'results100.csv')
    totals,tape=[],[]
    for bp in (11,22):
        ctrl,=[r for r in ref if r['year']=='2026' and r['side']=='both'
               and r['rising']=='1' and int(r['bp'])==bp]
        for arm,key,name in [('hold','all_pct','all'),('confirmed','selected_pct','oi_up')]:
            s,rows=account(data,arm,bp)
            if not isclose(s['fixed_usdt'],1000+10*float(ctrl[key]),abs_tol=1e-6):
                raise ValueError('fixed budget mismatch')
            s['arm']=name
            nav=1000.
            for row in rows:
                row['arm']=name
                row['oi_up']=row.pop('confirmed')
                m=row['margin']
                if not 0<=m<=.01*nav+1e-9 or not isclose(row['notional'],3*m):
                    raise ValueError('combined risk')
                row['per_coin_usdt']=row['notional']/3
                row['depth_verified']=False
                nav+=m*row['margin_return']
                if not isclose(nav,row['equity'],abs_tol=1e-9):
                    raise ValueError('ledger')
            profits=fsum(max(0,r['pnl']) for r in rows)
            losses=fsum(max(0,-r['pnl']) for r in rows)
            s.update(gains_usdt=profits,losses_usdt=losses,
                     profit_factor=profits/losses if losses else None,
                     min_order_usdt=min((r['per_coin_usdt'] for r in rows if r['margin']),default=None),
                     peak_margin_usdt=max(r['margin'] for r in rows),
                     worst_event_usdt=min(0,min(r['pnl'] for r in rows)))
            totals.append(s)
            tape.extend(rows)
    write('balances.csv',totals)
    write('decisions.csv',tape)


if __name__=='__main__':
    run()

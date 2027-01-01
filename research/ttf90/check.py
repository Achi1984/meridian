"""Reconcile published weekly returns without external data."""
import ast, csv, hashlib, json, math
from datetime import date, timedelta
from pathlib import Path


def check():
    report = json.loads(Path('results.json').read_text())
    path = Path('weekly.csv')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=report['journal_sha256']:
        raise ValueError('ledger digest')
    with path.open() as file:
        rows = list(csv.DictReader(file))
    if len(rows)!=261:
        raise ValueError('calendar')
    count,held = 0,0
    for j,r in enumerate(rows):
        day = date(2022,1,3)+timedelta(weeks=j)
        if str(day)!=r['monday'] or str(day-timedelta(days=8))!=r['snapshot']:
            raise ValueError(day)
        if j and r['previous']!=rows[j-1]['positive']:
            raise ValueError('discontinuity')
        warn = float(r['btc7'])>0 and int(r['positive'])<int(r['previous'])
        if str(warn)!=r['breadth']:
            raise ValueError('trigger')
        count += warn
        held += warn and bool(ast.literal_eval(r['w']))
    if (count,held)!=(report['alerts'],report['exposed_alerts']):
        raise ValueError('counts')
    for key in rows[0]:
        if key.endswith('_ret'):
            end = 1000*math.prod(1+float(r[key]) for r in rows)
            if round(end,2)!=report['7bp_lag0'][key[:-4]]['end']:
                raise ValueError(key)
    print('OK',len(rows),count,held)


if __name__=='__main__':
    check()

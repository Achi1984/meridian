"""Offline cross-check of the published ledger without any market data."""
import csv, json, math
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

rows = list(csv.DictReader(Path('weeks.csv').read_text().splitlines()))
report = json.loads(Path('report.json').read_text())
if len(rows)!=261 or Counter(r['phase'] for r in rows)!=report['weeks']:
    raise ValueError('weeks')
wealth = 1000
for j,r in enumerate(rows):
    if date.fromisoformat(r['day'])!=date(2022,1,3)+timedelta(weeks=j):
        raise ValueError('week gap')
    if not math.isclose(wealth,float(r['equity']),abs_tol=1e-7):
        raise ValueError('ledger')
    wealth *= 1+float(r['ret'])
if round(wealth,2)!=report['base']['end']:
    raise ValueError('wealth')
for key in ('positive99','beat99','fear'):
    if sum(bool(r[key]) for r in rows)!=report['coverage_'+key]:
        raise ValueError('coverage')
print('OK',len(rows),round(wealth,2))

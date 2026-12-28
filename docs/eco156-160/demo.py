"""Cubrik virtual account. Standalone snapshot, USD account and mixed quotes."""
from decimal import Decimal as D
from pathlib import Path
import json
s=json.loads((Path(__file__).resolve().parents[1]/'raw160/demo.json').read_text(),parse_float=D)
if not s['demo'] or s['currency']!='USD' or s['error']:raise ValueError('scope')
p=s['positions']
if not all(t['side'] in ('short','long') and t['openedAt']<'2027' for t in p):raise ValueError('position')
n={t['symbol']:t['quantity']*t['entryPrice'] for t in p}
if len(n)!=len(p):raise ValueError('duplicates')
res=s['equity']-s['balance']-sum(t['unrealizedPnl'] for t in p)
print(json.dumps(dict(count=len(p),without_platform_stop=[t['symbol'] for t in p if t['stopLoss'] is None],
                      residual=res,balanced=abs(res)<=D('.01'),gross_at_par=sum(n.values()),
                      largest=max(n,key=n.get),largest_pct=100*max(n.values())/sum(n.values()),
                      nominal=n,release=False),default=str,indent=2))

"""Descriptive reconstruction of the existing 97-bar reference on three recorded events."""
from statistics import median
from decimal import Decimal as D
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'raw155'
def before(c,t):
    x=json.loads((root/(c+'-before.json')).read_bytes())
    rows=x['data'][::-1]
    if x['code']!='0' or len(rows)!=98 or any(int(r[0])!=1797979500000-(98-i)*900000 or r[-1]!='1' for i,r in enumerate(rows)):
        raise ValueError('timeline')
    match={r[0]:r for r in json.loads((root/(c+'.json')).read_bytes())['data']}
    if any(r!=match[r[0]] for r in rows if r[0] in match):raise ValueError('revision')
    a=[list(map(D,r[:6])) for r in rows if int(r[0])<t][-97:]
    if len(a)!=97 or a[-1][0]+900000!=t:raise ValueError('cutoff')
    _,o,h,l,close,v=a[-1]
    return dict(high_vs_hour_pct=100*(h/a[-4][1]-1),close_vs_high_pct=100*(close/h-1),
                bar_pct=100*(close/o-1),volume_multiple=v/median(r[5] for r in a[:-1]))
if __name__=='__main__':
    print(json.dumps({c:before(c,t) for c,t in [('ETC',1797978600000),('ICP',1797979500000),('ENA',1797979500000)]},default=str,indent=2))

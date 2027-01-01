"""Calendar upper bound. Never impute missing strategy returns."""
import json
from pathlib import Path
import pandas as pd
p=Path('../qt121-140')
a=json.loads((p/'algo140.json').read_text())
m=json.loads((p/'mt140.json').read_text())
r=pd.read_csv(p/'daily.csv.gz')
dates=[d for d,_ in m['curve']]
cal={'ALGO120':tuple(str(pd.to_datetime(a[k],unit='ms',utc=True).date()) for k in ('start','observed_until')),
     'MT':(min(dates),max(dates)),'RE134':(r.date.min(),r.date.max())}
pd.DataFrame.from_dict(cal,orient='index',columns=['start','end']).to_csv('coverage.csv',index_label='strategy')
if max(d[0] for d in cal.values())<=min(d[1] for d in cal.values()):
    raise ValueError('review exact return synchronization before use')

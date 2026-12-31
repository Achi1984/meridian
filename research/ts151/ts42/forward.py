"""Offline TS48. Run only on independently reconciled weekly net returns."""
import sys
import pandas as pd
from review import forward, MODELS

PIN='0530aeaad859ae3c219e273d9541d68688958142'
def curve(rows,asof):
    if list(rows)!=['entry','rules','residual','raw'] or not rows.rules.eq(PIN).all():
        raise ValueError('wrong rules or schema')
    if not rows.entry.str.fullmatch(r'\d{4}-\d{2}-\d{2}T00:00:00Z').fillna(False).all():
        raise ValueError('explicit UTC entries required')
    frame=rows[MODELS].copy()
    frame.index=pd.to_datetime(rows.entry,utc=True)
    equity=forward(frame,asof)
    equity.index=equity.index+pd.Timedelta(days=7)
    equity.index.name='closed_utc'
    return equity

if __name__=='__main__':
    source,asof=sys.argv[1:]
    print(curve(pd.read_csv(source,dtype={'entry':'string'}),asof).to_csv(),end='')

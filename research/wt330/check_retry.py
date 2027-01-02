"""Reconcile attempted second reads against expected market-hour pairs."""
from pathlib import Path
import json
from study330 import COINS,utc,write

def check():
    missing=json.loads(Path('missing.json').read_text())
    out=[]
    for s in COINS:
        retry=json.loads(Path(s+'retry.json').read_text())
        if set(map(int,retry))!=set(missing[s]):
            raise ValueError('incomplete retry '+s)
        for h in missing[s]:
            sha,value=retry[str(h)]
            if sha or value!='HTTP Error 404: Not Found':
                raise ValueError(('reconcile before use',s,h,sha))
            out.append(dict(market=s,utc=utc(96+4*h),code=404))
    write('retry.csv',out)
    print(len(out),'rechecked hours')
if __name__=='__main__':check()

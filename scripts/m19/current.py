"""Read-only aggregate from main M13.04. Do not publish private balance rows."""
from ledger import guard,save
from datetime import datetime
import csv,sys
def aggregate(path):
    guard()
    with open(path,encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    result=[]
    keys=set()
    for r in rows:
        t=datetime.fromisoformat(r['Datenstand UTC'])
        guard(int(t.timestamp()*1000))
        key=(r['Gruppe'],r['Konto'])
        if key in keys: raise ValueError('duplicate')
        keys.add(key)
    for group in sorted({x['Gruppe'] for x in rows}):
        rr=[r for r in rows if r['Gruppe']==group]
        result.append(dict(group=group,count=len(rr),latest_utc=max(r['Datenstand UTC'] for r in rr),
            dated_26_dec=sum(r['Datenstand UTC'].startswith('2026-12-26') for r in rr),
            stress=sum(bool(r['Stress netto']) for r in rr),dd=sum(bool(r['Max. DD %']) for r in rr),
            funding=sum(bool(r['Funding laut Quelle']) for r in rr),cost=sum(bool(r['Kosten laut Quelle']) for r in rr)))
    return result
if __name__=='__main__': save('current.csv',aggregate(sys.argv[1]))

"""Offline reservations and frozen PR index."""
import json,sys
from ledger import guard,save,LOCK
from datetime import datetime
from pathlib import Path
from statistics import median
import csv
TASKS=[
 ('Inventory','#2345 #2601'),('Journal','#2606'),('Quality ranking','#2601'),
 ('Position overlap','#2601'),('Collector health','#2541 #2546'),
 ('Settlement','#2607'),('Research register','#2606 #2608'),
 ('ALGO annual','#2605'),('Volume swap','#2605'),('Market transfer','#2605')]
def reservations(rows):
    guard()
    ids=set()
    for r in rows:
        key=r['id']
        if not key or key in ids or not r['owner'].strip() or not r['sources'].strip() or r['stop_ms']!=LOCK:
            raise ValueError('invalid reservation')
        ids.add(key)
    return rows

def compare(rows):
    result=[]
    for cost in ('7','14'):
        data={(r['symbol'],r['volume']):r for r in rows if r['days']=='60' and r['bps']==cost}
        for group in ('all','ex_ALGO'):
            markets=sorted(s for s,v in data if v=='Binance' and (group=='all' or s!='ALGO'))
            for field in ('net','no3'):
                a=[float(data[s,'OKX'][field]) for s in markets]
                b=[float(data[s,'Binance'][field]) for s in markets]
                d=[x-y for x,y in zip(a,b)]
                result.append(dict(group=group,bps=cost,metric=field,n=len(d),okx_positive=sum(x>0 for x in a),
                    binance_positive=sum(x>0 for x in b),own_better=sum(x>0 for x in d),tied=sum(x==0 for x in d),
                    own_worse=sum(x<0 for x in d),median_okx=round(median(a),6),median_binance=round(median(b),6),
                    median_own_minus_foreign=round(median(d),6)))
    return result

if __name__=='__main__':
    guard()
    prs,results=map(Path,sys.argv[1:])
    index=[]
    for number,created,draft,title in json.loads(prs.read_text()):
        guard(int(datetime.fromisoformat(created).timestamp()*1000))
        index.append(dict(pr=number,created=created,draft=draft,title=title,url=f'https://github.com/Achi1984/meridian/pull/{number}'))
    if len(set(r['pr'] for r in index))!=len(index): raise ValueError('PR duplicate')
    save('open_prs.csv',index)
    save('registry.csv',reservations([dict(id=f'M19.{i:02}',task=t,owner='Codex',sources=s,stop_ms=LOCK,
            environment='offline',activation='none') for i,(t,s) in enumerate(TASKS,1)]))
    with results.open() as f: save('comparison.csv',compare(list(csv.DictReader(f))))

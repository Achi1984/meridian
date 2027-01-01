import csv
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import sys
ny=ZoneInfo('America/New_York')
fields={'CPI':['CPI m/m','Core CPI m/m'],'NFP':['Non-Farm Employment Change','Average Hourly Earnings m/m','Unemployment Rate']}
archive={}
for r in csv.reader(open(sys.argv[1])):
    if r[1]=='USD' and r[0]>='2020' and r[3] in sum(fields.values(),[]):
        local=datetime.fromisoformat(r[0]).astimezone(ny)
        if local.strftime('%H:%M')=='08:30' and r[4] and r[5]:
            archive[r[0][:10],r[3]]=[float(x.strip('K%')) for x in r[4:6]]
archive['2026-12-10','CPI m/m']=[-.1,-.1]
with open('calendar.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('day kind actual forecast core_or_wage estimate unemployment expected score strict'.split())
    for r in csv.DictReader(open(sys.argv[2])):
        d,k=r['day'],r['kind']
        if k not in fields: continue
        vals=[archive.get((d,a),['','']) for a in fields[k]]
        ok=all(x!='' for pair in vals for x in pair)
        if not ok: print('missing',d,k,vals)
        signs=[(1 if i!=2 else -1)*((a>b)-(a<b)) for i,(a,b) in enumerate(vals)]
        w.writerow([d,k,*sum(vals,[]),*(['',''] if k=='CPI' else []),sum(signs) if ok else '',int(ok and abs(sum(signs))==len(signs))])

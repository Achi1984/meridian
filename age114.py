"""Exploratory age sensitivity on the same cap basket. No search for optimal cutoffs."""
from collections import defaultdict
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
import json,sys
from report114 import ROOT,START,MONTHS,BAR,FIRST,LAST,MID,simulate,select,correlations,write
from sim114 import prepare


def run(folder,out):
    cap=json.loads((ROOT/'cap50.json').read_text())
    m=json.loads((folder/'manifest.json').read_text())
    signals=defaultdict(list)
    data={}
    for c in sorted({c for v in cap.values() for c in v['members']}.intersection(m['markets'])):
        raw=(folder/(c+'.json')).read_bytes()
        if sha256(raw).hexdigest()!=m['markets'][c]['sha256']:
            raise ValueError(c)
        data[c]=prepare(c,json.loads(raw),signals)
    for x in signals.values(): x.sort()
    corr=correlations(data)
    result=[]
    for days in (180,270,365,450,540):
        p=[]
        for i,j in zip(MONTHS,MONTHS[1:]+[LAST]):
            t=START+i*BAR
            now=datetime.fromtimestamp(t/1000,timezone.utc).date()
            coins={c for c,row in cap[str(t)]['members'].items()
                   if 0<=(now-datetime.strptime(row[2],'%Y-%m-%d').date()).days<days}
            p.append((i,j,coins))
        subset=select(signals,p)
        for risk in ('fixed','adaptive'):
            for label,start,end in [('24m',FIRST,LAST),('first',FIRST,MID),('last',MID,LAST)]:
                r=simulate(data,subset,corr,start,end,'maker','short',risk)
                result.append(dict(days=days,risk=risk,window=label,net=r['net'],stress=r['stress'],
                                   dd=r['dd'],fills=r['fills']))
        write(out/'age.csv',result)


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))

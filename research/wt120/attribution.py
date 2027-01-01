"""Diagnostic only. Compound observed subsets without re-entries."""
from math import prod
from pathlib import Path
import json,csv


def balance(rows,k):
    return round(150*prod(1+t[k] for t in rows),4)


def split():
    pairs=json.loads(Path('pairs.json').read_text())
    out=[['symbol','attempts','fills','misses','active_all','active_on_fills',
          'limit_on_fills','active_on_misses','wins_missed','losses_avoided','entry_days_filled']]
    for s in ['SOL','ALGO']:
        a=[x for x in pairs if x[0]==s]
        filled=[x for x in a if x[7]!='miss']
        missed=[x for x in a if x[7]=='miss']
        out.append([s,len(a),len(filled),len(missed),balance(a,5),balance(filled,5),
                    balance(filled,8),balance(missed,5),sum(x[5]>0 for x in missed),
                    sum(x[5]<0 for x in missed),len({x[1]//96 for x in filled})])
    return out


if __name__=='__main__':
    with open('attribution.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(split())

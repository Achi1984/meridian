"""Reconcile 412 phases with #2433 and check the weekly attribution."""
import csv
from check1450.reference import phase
from report50 import report,ACCOUNTS
from replay50 import write


def check():
    with open('weekly.csv') as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=412:
        raise ValueError('calendar')
    for r in rows:
        if phase(float(r['btc']),int(r['positive']),int(r['total']))!=r['phase']:
            raise ValueError('phase mismatch')
        for k in ACCOUNTS:
            r[k]=float(r[k])
    with open('results.csv') as f:
        for x in csv.DictReader(f):
            v=[float(r[x['rule']+x['bp']]) for r in rows if r['basket']==x['basket']]
            if len(v)!=206 or abs(sum(v)-float(x['net']))>.0052:
                raise ValueError('net mismatch')
            if abs(sum(sorted(v)[:-5])-float(x['ex5weeks']))>.0052:
                raise ValueError('concentration mismatch')
    write('phases',report(rows))


if __name__=='__main__':
    check()

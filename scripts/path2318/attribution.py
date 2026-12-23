"""Symmetric decomposition of the change in 96h net by all six factor orders."""
import csv
from itertools import permutations
from statistics import mean
from study import write

def read(name):
    with open(name+'.csv') as f:
        return list(csv.DictReader(f))

def explain(rows, family, sample):
    phases = ('bull','flat','bear')
    groups = []
    detail = []
    for b in ('early','late'):
        matches = [r for r in rows if r['family']==family and r['block']==b]
        counts, averages = [], []
        for phase in phases:
            values = [float(r['net']) for r in matches if r['regime']==phase]
            counts.append(len(values))
            averages.append(mean(values))
            detail.append(dict(sample=sample, family=family, block=b, phase=phase,
                               n=len(values), net=sum(values), per_week=mean(values)))
        groups.append((len(matches),[n/len(matches) for n in counts],averages))
    def total(state):
        n,p,u = [groups[j][i] for i,j in enumerate(state)]
        return n*sum(x*y for x,y in zip(p,u))
    effects = [0.]*3
    for order in permutations(range(3)):
        state = [0,0,0]
        for i in order:
            before = total(state)
            state[i] = 1
            effects[i] += (total(state)-before)/6
    delta = total([1]*3)-total([0]*3)
    assert abs(sum(effects)-delta)<1e-7
    return detail, dict(sample=sample,family=family,delta=delta,count=effects[0],
                        mix=effects[1],within=effects[2])

if __name__=='__main__':
    phases={r['day']:r['regime'] for r in read('entries')}
    prior=[dict(r,regime=phases[r['day']]) for r in read('prior')]
    current=[r for r in read('ledger') if (r['rule'],r['cost'],r['trim'])==('96','1','0')]
    details, effects = [], []
    for label,rows in [('minute',current),('original',prior)]:
        for family in ('reference','pair_eth'):
            cells,summary=explain(rows,family,label)
            details.extend(cells)
            effects.append(summary)
    write('phases',details)
    write('effects',effects)

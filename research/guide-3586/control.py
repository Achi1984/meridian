"""Timing comparison. See CONTROL.md."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from statistics import median
import math
import replay as model


def sample(line):
    sym,y,n,m,_,count,total,stress,digest = line.split()
    bars,rates,actual = model.load(sym,int(y))
    assert digest == actual and len(bars)==int(n) and len(rates)==int(m)
    trades = model.replay(bars,rates)
    assert len(trades) == int(count)
    for k,target in [('net',total),('stress',stress)]:
        assert math.isclose(sum(t[k] for t in trades),float(target),abs_tol=1e-8)
    prefix = [0.]
    for i,b in enumerate(bars):
        prefix.append(prefix[-1]+(rates.get(b[0],0)*bars[i-1][4] if i else 0))
    rng = Random('3586'+sym+y)
    scores = []
    for shift in [0.] + [rng.random() for _ in range(1000)]:
        score = 0.
        for t in trades:
            width = (t['end']-t['start'])//model.STEP+1
            base = (t['start']-bars[0][0])//model.STEP
            size = len(bars)-width+1
            i = (base+int(shift*size))%size
            j = i+width-1
            a,z = bars[i][1],bars[j][4]
            change = t['side']*(z-a-(prefix[j+1]-prefix[i+1]))
            score += (change-.0008*(a+z))/a*t['entry']/t['risk']
        scores.append(score)
    return scores


if __name__ == '__main__':
    lines = sorted(Path(__file__).with_name('baseline.txt').read_text().splitlines())
    assert len(lines)==9
    with ThreadPoolExecutor(3) as pool:
        samples = list(pool.map(sample,lines))
    for label,seq in [('ALL',samples)]+[(s,[v for l,v in zip(lines,samples) if l.startswith(s)])
                                        for s in ('BTC','ETH','SOL')]:
        obs,*null = map(sum,zip(*seq))
        print('CONTROL',label,obs,median(null),sorted(null)[949],sum(v>=obs for v in null))

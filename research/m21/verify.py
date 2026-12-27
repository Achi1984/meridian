"""Model-independent fee and ratio controls, with month-level accounting."""
import sys,math,csv
from pathlib import Path
import markets,claude11,copilot31


def verify(root,out):
    fees=0
    ratios=set()
    def check(a,b,mult,cost,p,i,lag,score):
        nonlocal fees
        compare=copilot31.fees(a.tolist(),b.tolist(),mult)
        if abs(cost-compare)>1e-8:
            raise ValueError('cost')
        fees+=1
        if p is None:
            return
        for j in range(4):
            k=(i,j,lag,mult)
            if k in ratios:
                continue
            series=[float(p[t,j]) for t in range(i-lag-20,i-lag+1)]
            if abs(claude11.ratio(series,j==0,mult)-score[j])>1e-8:
                raise ValueError('signal')
            ratios.add(k)
    markets.run(root,out,check)
    with (out/'monthly.csv').open() as f:
        logs=list(csv.DictReader(f))
    with (out/'scores.csv').open() as f:
        for x in csv.DictReader(f):
            g=[r for r in logs if all(r[k]==x[k] for k in ('era','lag','mult'))]
            if any(r['signal']>=r['date'] for r in g):
                raise ValueError('time')
            for prefix in ('','equal_'):
                if abs(math.fsum(float(r[prefix+'fee']) for r in g)-float(x[prefix+'cost']))>1e-6:
                    raise ValueError('fees')
                if abs(float(g[-1][prefix+'end'])-1000-float(x[prefix+'net']))>1e-6:
                    raise ValueError('net')
    if (len(ratios),fees,len(logs))!=(2096,1596,524):
        raise ValueError((len(ratios),fees,len(logs)))
    print(len(ratios),'scanner values and',fees,'fee calculations verified')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))

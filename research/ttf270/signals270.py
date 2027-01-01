"""Fixed protocol #3905. All features end before the decision-day open."""
from source270 import *
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'ttf120'))
from inputs120 import load

BEGIN = DAYS.index(date(2022,1,1))
STAGES = ('accel','flow','accum')
# Same signal dates for both execution delays, including the exit open.
LIMIT = len(DAYS)-8


def features(a,b,t):
    if t<21:
        raise ValueError('history')
    r = a[t-1][3]/a[t-8][3]-1
    gap = r-(b[t-1][3]/b[t-8][3]-1)
    prior = a[t-8][3]/a[t-15][3]-b[t-8][3]/b[t-15][3]
    score = gap-prior
    x,y = a[t-7:t],a[t-14:t-7]
    vol = sum(z[4] for z in x)
    ratio = vol/sum(z[4] for z in y)
    share = sum(z[5] for z in x)/vol
    span = lambda w:max(z[1] for z in w)/min(z[2] for z in w)-1
    width,previous = span(x),span(y)
    high = max(z[1] for z in a[t-21:t-1])
    accel = r>0 and gap>0 and score>0
    flow = accel and ratio>1 and share>.5
    accum = flow and width<previous and a[t-1][3]<=high
    return dict(score=score,gap=gap,prior=prior,ratio=ratio,share=share,width=width,
                previous=previous,high=high,accel=accel,flow=flow,accum=accum)


def signals(d,coins,limit=LIMIT):
    result = {stage:{} for stage in STAGES}
    for t in range(BEGIN,limit):
        values = {k:features(d[k],d['BTC'],t) for k in coins}
        for stage in STAGES:
            best = max((k for k in coins if values[k][stage]),key=lambda k:values[k]['score'],default=None)
            if best:
                result[stage][t] = (best,values[best])
    return result


def entries(picks):
    free = BEGIN
    result = {}
    for t in sorted(picks):
        if t>=free:
            result[t] = picks[t]
            free = t+7
    return result


def jobs_for(trades):
    return {(k,DAYS[t-lag]) for t,(k,_) in trades.items() for lag in (2,9)}


def oi_point(job):
    try:
        return load(job)
    except Exception as exc:
        print(job,str(exc)[:100],flush=True)
        return None


def get_oi(jobs):
    Path('oi').mkdir(exist_ok=True)
    jobs = sorted(jobs)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return dict(zip(jobs,pool.map(oi_point,jobs)))

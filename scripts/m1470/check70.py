"""Cross-check archived inputs, prior fills and fixed reference group."""
from run70 import ROOT,index_oi,csv
from math import isclose


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def check():
    with open('oi.csv') as f:
        current=index_oi(csv.reader(f))
    with open('targets.csv') as f:
        assert list(current)==[(coin,int(t)) for coin,t in csv.reader(f)]
    with open(ROOT/'m1420/oi.csv') as f:
        previous=index_oi(csv.reader(f))
    common=current.keys() & previous.keys()
    assert len(common)==599 and all(current[k]==previous[k] for k in common)
    def fills(path):
        return {(r['basket'],r['coin'],r['t']):float(r['net']) for r in rows(path)}
    a,b=fills('entries.csv'),fills(ROOT/'m1465/entries.csv')
    assert len(a)==1530 and a.keys()==b.keys()
    assert all(isclose(a[key],b[key],abs_tol=1e-7) for key in a)
    ref=next(r for r in rows(ROOT/'m1465/oi.csv')
             if r['oi']=='flat_or_down' and r['funding']=='positive')
    group=next(r for r in rows('profile.csv') if r['sample']=='old_2025plus'
               and r['rule']=='oi' and r['status']=='blocked')
    assert all(ref[k]==group[k] for k in ('n','wins','net','mean_per1000'))


if __name__=='__main__':
    check()

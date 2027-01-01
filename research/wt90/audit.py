"""Audit signed historical returns against the two pinned external reference modules."""
import csv,json,math
from itertools import product
from pathlib import Path
from validate import streak
from streak_ref import streak as cp
from net_ref import net


def audit():
    tape=json.loads(Path('replay.json').read_text())
    with open('results.csv') as file:
        totals={x['arm']:x for x in csv.DictReader(file) if x['period']=='all'}
    report=[]
    for arm,records in tape.items():
        past=-1
        returns=[]
        for s,j,i,d,p,q,carry,r,stress,state,reason in records:
            assert past<j<=i
            past=i
            for fee,expected in ((.0007,r),(.0014,stress)):
                assert math.isclose(net(p,q,d,carry,fee,nominal=.01/.015),expected,abs_tol=1e-12)
            returns.append(r)
        length,loss=cp(returns)
        assert length==int(totals[arm]['max_streak'])
        assert abs(100*loss-float(totals[arm]['loss_pct']))<=.000051
        assert abs(150*math.prod(1+x for x in returns)-float(totals[arm]['balance']))<=.000051
        for sign in (-1,0,1):
            values=[a[7] for a in records if a[9]==sign]
            report.append([arm,sign,len(values),sum(v>0 for v in values),
                           round(150*math.prod(1+v for v in values),4)])
        print(arm,len(returns),length,loss)
    with open('btc.csv','w',newline='') as file:
        csv.writer(file,lineterminator='\n').writerows([['arm','btc24','count','wins','balance']]+report)
    for v in product([-.1,-.01,0,.01],repeat=8):
        a,b=cp(v),streak(v)
        assert a[0]==b[0] and abs(a[1]-b[1])<1e-12


if __name__=='__main__':
    audit()

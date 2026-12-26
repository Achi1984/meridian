"""Exploratory missing-rate scenarios. Never substitute them for actual history."""
from algo import *
JAN2022=1640995200000
def run(root,out):
    b,r,start=load(root)
    sig=select(candidates(b),*pressure(root))
    results=[]
    for a,z,label in [(START,JAN2022,'2021'),(START,CUT,'2021_23'),(START,END,'2021_26')]:
        for charge in (-10,0,10):
            rates={t:r.get(t,charge/10000) for t in range(a,z,32*STEP)}
            for cost in (7,14):
                name=f'{label}_assumed_{charge}bp_fee{cost}'
                row,ts=simulate(b,rates,sig,a,z,'long',cost,name)
                del row['missing']
                row['assumed_events']=sum(t not in r for x in ts for t in range(x['entry']+STEP,x['exit']+1,STEP) if (t-START)%(32*STEP)==0)
                results.append(row)
    save(out/'hypothetical.csv',results)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

"""Partial identification of equity under every combination of unknown triggers.
No fabricated liquidation records. All returns conditional on the frozen model.
"""
from csv import DictReader
import json
from months270 import ORIGIN,BAR,START,END,DAY,Path,utc,write
from run import flags,trade

def opportunities():
    data=json.loads(Path('context.json').read_text())
    bars,btc=data['bars'],data['btc']
    rates={int(k):v for k,v in data['rates'].items()}
    oi=data['oi']
    options=[]
    with open('opportunities.csv') as f:
        for r in DictReader(f):
            t=int(r['t'])
            j=(t-ORIGIN)//BAR
            options.append((j,False,int(r['exit'])))
    from datetime import datetime
    for h in json.loads(Path('months.json').read_text())['missing']:
        t=int(datetime.fromisoformat(h).timestamp()*1000)
        for k in range((t-ORIGIN)//BAR,(t-ORIGIN)//BAR+4):
            options.append((k+2,True,None))
    out=[]
    for j,optional,exit_expected in sorted(options):
        k=j-2
        eligible=[d for d in (-1,1) if btc[j-1][3]>btc[j-97][3] and
                  all(flags(d,*bars[k][4:6],*bars[k+1][4:6],oi[str(k)],oi[str(k+1)]))]
        if not eligible:
            assert optional
            continue
        d,=eligible
        last,reason,r,z=trade(bars,rates,set(data['gaps']),j,len(bars),d)
        assert reason not in ('missing','end')
        assert optional or ORIGIN+last*BAR==exit_expected
        out.append(dict(t=ORIGIN+j*BAR,exit=ORIGIN+last*BAR,optional=int(optional),direction=d,r=r,z=z))
    assert all(x['t']<y['t'] for x,y in zip(out,out[1:]))
    return out

def bounds(rows,multiple):
    # For equal occupancy only extreme balances matter because all factors are positive.
    state={0:(150.,150.)}
    for r in rows:
        nxt={}
        def add(exit_,lo,hi):
            a,b=nxt.get(exit_,(lo,hi))
            nxt[exit_]=(min(a,lo),max(b,hi))
        factor=1+r['r']+(multiple-1)*(r['z']-r['r'])
        assert factor>0
        for busy,(lo,hi) in state.items():
            if busy>=r['t'] or r['optional']:add(busy,lo,hi)
            if busy<r['t']:add(r['exit'],lo*factor,hi*factor)
        state=nxt
    return [min(lo for lo,hi in state.values()),max(hi for lo,hi in state.values())]

def main():
    rows=opportunities()
    write('bounds_inputs.csv',rows)
    result={}
    edge=START+31*DAY
    for name,start,end in [('combined',START,END),('October',START,edge),('November',edge,END)]:
        group=[r for r in rows if start<=r['t']-2*BAR<end]
        result[name]=dict(optional=sum(r['optional'] for r in group),
                          known=sum(1-r['optional'] for r in group),
                          limits=[bounds(group,i) for i in [1,2,3]])
    print(result)
    Path('bounds.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

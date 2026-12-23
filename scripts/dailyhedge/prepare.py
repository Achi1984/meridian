import csv, hashlib, sys
from datetime import date
from statistics import stdev
from pathlib import Path
from select30 import load, BLOCKS, EXCLUDED, DAY

def build(source):
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='5df8d902251a0274c1da6a1bbf050cdd01e9fe9189c19ea373c29d6a823ae4c3'
    with source.open() as f:
        share = {date.fromisoformat(r['day']):float(r['share']) for r in csv.DictReader(f) if r['share']}
    data=load()
    bounds={c:(min(s),max(s)) for c,s in data.items() if c[:-4] not in EXCLUDED}
    with open('plan.csv','w') as f,open('audit.csv','w') as g:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('day block weekly dom coin rank distance volume illiquid accel'.split())
        audit=csv.writer(g,lineterminator='\n')
        audit.writerow('day possible_missing candidates'.split())
        for block,start,end in BLOCKS:
            d=start
            while d<end:
                days=[d-i*DAY for i in range(8,1,-1)]
                top,holes=[],[]
                for c,(first,last) in bounds.items():
                    if first>days[0] or last<days[-1]:
                        continue
                    bars=[data[c][x] for x in days if x in data[c]]
                    if bars:
                        v=sum(b[2] for b in bars)
                        if len(bars)==7:
                            top.append((-v,c,bars))
                        else:
                            holes.append((c,v*7/len(bars)))
                selected=sorted(top)[:30]
                missing=[c for c,v in holes if v>=-selected[-1][0]]
                audit.writerow([d,len(missing),' '.join(sorted(missing))])
                if len(missing)<2:
                    eth=[data['ETHUSDT'][x][1]/data['ETHUSDT'][x][0]-1 for x in days]
                    ill=sorted(((-abs(z/o-1)/v,c) for _,c,bars in selected for o,z,v in [bars[-1]]))[:6]
                    order=sorted((b[-1][1]/b[0][0],c,b) for _,c,b in selected)
                    dom=int(share[days[-1]]>share[d-9*DAY]) if days[-1] in share and d-9*DAY in share else ''
                    for i,(_,c,bars) in enumerate(order[:5],1):
                        ret=[z/o-1 for o,z,v in bars]
                        distance=max(.02,2*stdev((x-y)/2 for x,y in zip(eth,ret)))
                        out.writerow([d,block,int((d-start).days%7==0),dom,c,i,distance,
                                      int(3*bars[-1][2]>=sum(b[2] for b in bars[:-1])),
                                      int(c in dict((c,x) for x,c in ill)),int(ret[-1]-ret[-2]>=.05)])
                d+=DAY

if __name__=='__main__':
    build(Path(sys.argv[1]))

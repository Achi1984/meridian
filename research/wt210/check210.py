import csv,json
from statistics import median
from pathlib import Path
from tape210 import source,select,contact,DAY
from report import summary,day,value
from inventory import calendar

def write(name,header,rows):
    with open(name,'w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def years():
    data=[]
    for gate in (True,False):
        rows=list(select(source(),gate))
        for yr in ['all',*map(str,range(2022,2027))]:
            subset=[r for r in rows if day(r)[:4]!=yr]
            data.append([int(gate),*summary(yr,subset)])
    write('years.csv','btc excluded trades missing days wins end dd_pct double triple minus3 streak best_dates',data)

def load():
    groups=[g for k in range(4) for g in json.loads(Path(f'exit{k}.json').read_text())]
    assert len({g[0] for g in groups})==len(groups)==58
    out={x['t']:x for _,_,batch in groups for x in batch}
    assert len(out)==sum(len(g[2]) for g in groups)==107
    return out

def analyze():
    data=load()
    rows=[]
    equity=150.
    for r in select(source()):
        x=data[r['t']]
        t,d,size,age,b,a,bq,aq=x['book']
        assert d==-r['d'] and abs(size-equity*2/3/r['p'])<1e-10
        equity*=1+r['r']
        pts=x['evidence']
        i,status,j=contact(r['p'],r['d'],[(ts,v) for k,ts,v in pts])
        assert pts[i][0]==x['i'] and pts[j][0]==x['j'] and pts[j-1][0]==x['j']-1
        assert t==pts[i][1]+1000 and status==x['status']
        def disadvantage(price):
            return 10000*d*(price/r['q']-1)
        mark=disadvantage(a if d==1 else b) if age!=None else None
        available=aq if d==1 else bq
        rows.append([r['t'],r['exit'],r['status'],status,t-1000,pts[j][1]-t+1000,
                     disadvantage(pts[j][2]),mark,size,available,x['count']])
    write('fills.csv','entry exit_bar model first hit_ms delay_ms print_bp quote_bp size visible prints',rows)
    for reason in ('all','sl','tp'):
        sub=[r for r in rows if reason=='all' or r[2]==reason]
        print(reason,len(sub),'agreed',sum(r[2]==r[3] for r in sub),'size ok',sum(r[9]!=None and r[9]>=r[8] for r in sub),'prints',sum(r[10] for r in sub))
        for i in [5,6,7]:
            z=[r[i] for r in sub if r[i]!=None]
            print(i,len(z),median(z),max(z),sum(x>7 for x in z),sum(x>14 for x in z),sum(x>21 for x in z))
    print('worst',max(rows,key=lambda x:x[6]))

def inventory():
    samples,lists=json.loads(Path('inventory.json').read_text())
    known={d:(n,b) for d,h,e,n,b in samples if h and not e}
    assert len(known)==59
    prior=json.loads(Path('../wt180/SOL.json').read_text())[0]
    assert all(prior[d[:7]].get('burst',0)==b for d,(n,b) in known.items())
    print('inventory',len(known),sum(x[0] for x in known.values()),sum(x[1] for x in known.values()),lists)
    write('coverage.csv','date observed messages_in_bar bursts',(
        [d,int(d in known),*known.get(d,('',''))] for d in map(str,calendar())))


def contribution():
    rows=list(select(source()))
    before=value([r for r in rows if day(r)[:4]<'2025'])
    after=value([r for r in rows if day(r)[:4]<='2025'])
    rest=value([r for r in rows if day(r)[:4]!='2025'])
    print('2025',before,after,after-before,(after-before)/(value(rows)-150),
          'including compounding',(value(rows)-rest)/(value(rows)-150))

def depth():
    by_ms={x['book'][0]:x['book'] for x in load().values()}
    for row in json.loads(Path('depth.json').read_text()):
        if len(row)!=6:
            print(row)
            continue
        ms,d,qty,a,b,levels=row
        assert by_ms[ms][:3]==[ms,d,qty]
        assert all(0<=ms*1000-int(t)<=1000000 for t in (a,b))
        remaining=qty
        cost=0
        for p,q in levels:
            used=min(q,remaining)
            cost+=used*p
            remaining-=used
        print(ms,'levels',len(levels),'residual',remaining,'vwap',cost/qty if not remaining else None)

if __name__=='__main__':
    years()
    analyze()
    inventory()
    contribution()
    depth()

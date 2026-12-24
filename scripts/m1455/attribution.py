"""Exploratory bridge from fixed fills to portfolio P&L, at 7 bp."""
from run55 import (Book, EARLY, LATE, Path, Counter, defaultdict, data, end,
                   paired, permit, read, signals, triggers, write, sys)
import csv


class Trace(Book):
    def __init__(self,k):
        super().__init__(k,7)
        self.trace={}
        self.fees=self.paid=0.
        self.busy=set()

    def step(self,start,i,b,r,orders):
        for c,(j,amt,s,paid,w) in self.open.items():
            value=amt*b[c][i][0]/b[c][j][0]
            self.paid+=s*value*r[c].get(i,0)
        fills=super().step(start,i,b,r,orders)
        for c,amt in fills:
            j=end(b[c],i,orders[c],self.rule)
            self.fees+=amt*self.fee*(1+b[c][j][0]/b[c][i][0])
            self.trace[start,i,c]=amt
        for c in orders:
            if c in self.open and self.open[c][0]<i:
                self.busy.add((start,i,c))


def explain(roots,basket):
    books={k:Trace(k) for k in ('pause','extend','trail','short')}
    stats=defaultdict(Counter)
    for m in EARLY+LATE:
        if m<'2023-01':
            continue
        start,b,r,q=data(roots,basket,m)
        paused={int(x['score']) for x in read('decisions') if x['basket']==basket and
                x['month']==m and x['paused']=='1'}
        events=signals(b,r,q,start,m,basket)
        shorts=defaultdict(dict)
        for c in q:
            for i in triggers(b[c],q[c]):
                shorts[i][c]=-1
        for i in range(97,len(b['BTC'])):
            long={c:1 for c,x in events.get(i,{}).items() if permit('pause',x,paused)}
            for k,a in books.items():
                orders=shorts.get(i,{}) if k=='short' else long
                if orders or a.open:
                    a.step(start,i,b,r,orders)
            for c in long:
                key=(start,i,c)
                orig=books['pause'].trace.get(key,0)
                for k in ('extend','trail'):
                    a=books[k]
                    amt=a.trace.get(key,0)
                    if orig==amt:
                        continue
                    label='missed' if not amt else 'added' if not orig else 'resized'
                    stats[k][label]+=1
                    stats[k]['same_coin']+=key in a.busy
                    stats[k][label+'_delta']+=paired(b[c],r[c],i,amt-orig,k,a.fee)[1]
    result=[]
    for k,a in books.items():
        x=dict(basket=basket,rule=k,gross=round(a.cash-4000+a.fees+a.paid,2),
               fees=round(a.fees,2),funding=round(a.paid,2),net=round(a.cash-4000,2))
        for field in ('missed','same_coin','added','resized','missed_delta','added_delta','resized_delta'):
            x[field]=round(stats[k][field],2)
        result.append(x)
    with open("results.csv") as f:
        ref={v["rule"]:float(v["net"]) for v in csv.DictReader(f) if v["basket"]==basket and v["bp"]=="7"}
    with open("matched.csv") as f:
        same={v["rule"]:float(v["net"]) for v in csv.DictReader(f) if v["basket"]==basket and v["bp"]=="7"}
    for x in result:
        if x["net"]!=ref[x["rule"]]:
            raise ValueError("account mismatch")
        if x["rule"] in same and abs(same[x["rule"]]+sum(x[k] for k in x if k.endswith("_delta"))-x["net"])>.026:
            raise ValueError("attribution mismatch")
    return result


if __name__=='__main__':
    roots=list(map(Path,sys.argv[1:]))
    write('bridge',explain(roots,'old')+explain(roots,'new'))

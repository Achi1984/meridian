"""Descriptive attribution, no search or rule changes."""
from compare import read, OKX, BIN, START, signals, median, simulate, summary, save, stamp, STEP
import sys
from collections import Counter

def checks(b,i):
    p=b[i-1]
    return dict(high=p['high']/b[i-4]['open']-1,red=p['close']<p['open'],
                pullback=1-p['close']/p['high'],volume=p['volume']/median(x['volume'] for x in b[i-97:i-1]))

def main(ok,binance):
    tape={}; timing=[]; bars={}
    for name,file,h in [('OKX',ok,OKX),('Binance',binance,BIN)]:
        b,r=read(file,h)
        b=[p for p in b if p['time']>=START]
        sig=signals(b)
        bars[name]=b
        ts,_,_=simulate(b,r,sig,1)
        tape[name]=(set(sig),{x['i']:x for x in ts})
        for delay in [0,1]:
            for cost in [1,2]:
                tr,draw,p=simulate(b,r,[i+delay for i in sig],cost)
                days=Counter()
                for x in tr:
                    days[x['entry'][:10]]+=x['net']
                timing.append(dict(exchange=name,delay_minutes=delay*15,cost=cost,**summary(tr,draw,p),
                                   no3days=sum(days.values())-sum(max(0,v) for _,v in days.most_common(3))))
    swap=[]
    for execution,file,h in [('OKX',ok,OKX),('Binance',binance,BIN)]:
        _,r=read(file,h)
        for price in bars:
            for volume in bars:
                spliced=[dict(x,volume=v['volume']) for x,v in zip(bars[price],bars[volume])]
                for cost in [1,2]:
                    ts,draw,p=simulate(bars[execution],r,signals(spliced),cost)
                    swap.append(dict(price=price,volume=volume,execution=execution,cost=cost,**summary(ts,draw,p)))
    save('swap.csv',swap)
    results=[]
    for i in sorted(tape['OKX'][0]|tape['Binance'][0]):
        row={'at':stamp(START+i*STEP)}
        for name,(sig,trades) in tape.items():
            state='entered' if i in trades else 'busy_or_end' if i in sig else 'absent'
            d=checks(bars[name],i)
            reasons=[k for k,v in [('high',d['high']<.02),('red',not d['red']),('pullback',d['pullback']<.005),('volume',d['volume']<1.5)] if v]
            row[name]=state
            row[name+'_net']=trades[i]['net'] if i in trades else None
            row[name+'_failed']='+'.join(reasons) if state=='absent' else ''
            row.update({name+'_'+k:v for k,v in d.items()})
        results.append(row)
    save('attribution.csv',results)
    save('delay.csv',timing)
if __name__=='__main__':
    main(*sys.argv[1:])

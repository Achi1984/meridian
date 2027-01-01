"""Optional timing cross-check against the functions in Claude #2338."""
import csv,sys,gzip,json
from pathlib import Path
from scripts.audit2336.reference import Candle,is_squeeze_signal,trailing_stop_exit

def compare(src):
    cases={(r['coin'],r['day']):r for i in range(2)
           for r in csv.DictReader((src/'stop'/f'cases{i}.csv').open())}
    times={(r['coin'],r['day'],r['rule']):int(r['t']) for r in csv.DictReader(open('ledger.csv'))}
    count=0
    for part in range(8):
        with gzip.open(f'raw{part}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                if err: continue
                r=cases[c,d]
                candles=[Candle(*v) for v in bars]
                x=candles[0].open
                # Start the reference trail after the activation low, with no initial loss stop.
                k=next((i for i,v in enumerate(candles) if v.low<=x*.9*(1+1e-13)),None)
                trail=7200
                if k is not None:
                    j,_,why=trailing_stop_exit(candles,k,x,float('inf'),.05)
                    if why=='stop': trail=j+1
                squeeze=7200
                if float(r['oi'] or 'nan')>0 or float(r['fundingBP'] or 'nan')<0:
                    squeeze=next((i+2 for i in range(59,7198)
                                  if candles[i].close>=candles[i-59].open*1.03
                                  and is_squeeze_signal(candles,i,.6,.03)),7200)
                for rule,expected in [('trail',trail),('squeeze',squeeze)]:
                    if times[c,d,rule]!=expected:
                        print(c,d,rule,expected,times[c,d,rule])
                count+=1
    print('Compared',count,'paired trigger times')
if __name__=='__main__': compare(Path(sys.argv[1]))

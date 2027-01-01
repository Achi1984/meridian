"""WT71–75. ALGO 120/240 from scripts/reversal{120,240}/paper.py, signal().
Use the WT90 budget per position and the original full-notional reference.
"""
from datetime import date
from statistics import median
from replay import summary


def signals(bars,first,end):
    for i in range(first,end):
        o,h,_,c,v=bars[i-1][:5]
        if (h>=1.02*bars[i-4][0] and c<o and c<=.995*h and
                v>=1.5*median(b[4] for b in bars[i-97:i-1])):
            yield i


def run(data,rates,gaps,first,end):
    bars=data['ALGO']
    def idx(y,m):
        return (date(y,m,1)-date(2021,12,30)).days*96
    slots=list(signals(bars,first,end))
    periods=[('all',first,end)]+[(str(y),idx(y,1),min(end,idx(y+1,1))) for y in range(2022,2026)]
    periods.append(('check24',idx(2024,1),idx(2024,12)-2))
    for label,a,z in periods:
        for hold in (8,16):
            free=a
            missed=0
            trades=[]
            for j in slots:
                i=j+hold
                if j<free or i>=z:
                    continue
                free=i
                if any(j<t<=i for t in gaps['ALGO']) or not bars[j][4] or not bars[i][4]:
                    missed+=1
                    continue
                buy,sale=bars[j][0],bars[i][0]
                carry=sum(bars[t][0]*rates['ALGO'][t] for t in range(j+1,i+1) if t in rates['ALGO'])
                returns=[(sale-buy-carry-(sale+buy)*fee)/buy for fee in (.0007,.0014)]
                trades.append((j//96,*returns,0,0))
            matched=[(d,r*2/3,s*2/3,0,0) for d,r,s,_,_ in trades]
            print('BENCH90',','.join(map(str,[label,hold*15,missed,*summary(matched)[:6],*summary(trades)[2:6]])),flush=True)

"""Diagnostic counts, ALGO 15m pressure signals, entry at next open."""
import numpy as np
from statistics import median
from download import *
from datetime import timezone

def analyze(root):
    guard()
    b=json.loads((root/'ALGO_bars.json').read_bytes())['bars']
    actual={int(k):v for k,v in json.loads((root/'ALGO_actual_times.json').read_bytes()).items()}
    buy={}
    for v in ['spot','perp']:
        with np.load(root/('ALGO_'+v+'.npz')) as z:
            if list(z['time'])!=[x['time'] for x in b]: raise ValueError('calendar')
            buy[v]=np.divide(z['buy'],z['volume'],out=np.full(len(b),np.nan),where=z['volume']>0)
    for start in [FIRST,CONTINUOUS]:
        for side in ['long','short','both']:
            guard()
            free=count=entry=exit=missing=zero=late=0
            rates=json.loads((root/'ALGO_bars.json').read_bytes())['rates']
            for i in range((start-FIRST)//STEP+100,len(b)-16):
                if i<free:continue
                x=b[i-1]
                spot=buy['spot'][i-1]
                perp=buy['perp'][i-1]
                base=b[i-4]['open']
                long=side!='short' and x['high']>=1.02*base and x['close']<x['open'] and x['close']<=.995*x['high'] and perp>.5 and spot<=.5
                short=side!='long' and x['low']<=.98*base and x['close']>x['open'] and x['close']>=1.005*x['low'] and perp<.5 and spot>=.5
                if not(long or short) or x['volume']<1.5*median(q['volume'] for q in b[i-97:i-1]):continue
                free=i+16
                count+=1
                entry+=b[i]['time'] in actual
                exit+=b[free]['time'] in actual
                zero+=int(not b[i]['volume'] or not b[free]['volume'])
                if not b[i]['volume'] or not b[free]['volume']: print('zero',i,datetime.fromtimestamp(b[i]['time']/1000,timezone.utc),b[i]['volume'],b[free]['volume'])
                for y in b[i+1:free+1]:
                    t=y['time']
                    if t%SLOT==0 and str(t) not in rates: missing+=1
                    if actual.get(t,t)-t>30000: late+=1
            print(start,side,count,entry,exit,zero,late,missing)
if __name__=='__main__':analyze(Path(sys.argv[1]))

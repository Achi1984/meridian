"""M19.14 descriptive cross-venue volume persistence."""
from download import START,END,STEP,SYMBOLS,guard
import csv, hashlib, itertools, json, math, sys
from pathlib import Path
from statistics import median
HERE=Path(__file__).parent

def flags(v):
    if any(not math.isfinite(x) or x<0 for x in v): raise ValueError('volume')
    out=[]
    for i in range(96,len(v)):
        ref=median(v[i-96:i])
        if ref<=0: raise ValueError('undefined ratio')
        out.append(v[i]>=1.5*ref)
    return out

def compare(x,y,state):
    if len(x)!=len(y): raise ValueError('alignment')
    counts=[0,0]
    hits=[0,0]
    for i in range(len(y)-1):
        if state!='all' and y[i]!=state: continue
        counts[x[i]]+=1
        hits[x[i]]+=int(y[i+1])
    if not all(counts): raise ValueError('empty group')
    p0,p1=[100*a/b for a,b in zip(hits,counts)]
    return dict(target_at_t=state,n=sum(counts),base_pct=round(100*sum(hits)/sum(counts),5),
                source_high_n=counts[1],next_hits_high=hits[1],next_pct_high=round(p1,5),
                source_low_n=counts[0],next_hits_low=hits[0],next_pct_low=round(p0,5),
                difference_pp=round(p1-p0,5))

def run(root):
    guard()
    manifest=json.loads((HERE/'manifest.json').read_text())
    output=[]
    for symbol in SYMBOLS:
        guard()
        bars=json.loads((root/(symbol+'.json')).read_text())['bars']
        if [b['time'] for b in bars]!=list(range(START,END,STEP)): raise ValueError('OKX clock')
        streams={'OKX':flags([b['volume'] for b in bars])}
        for venue in ['spot','perp']:
            file=root/f'{symbol}_{venue}.json'
            if hashlib.sha256(file.read_bytes()).hexdigest()!=manifest[file.name]: raise ValueError(file.name)
            streams[venue]=flags(json.loads(file.read_text()))
        for a,b in itertools.permutations(streams,2):
            for state in ['all',0,1]:
                output.append(dict(symbol=symbol,source=a,target=b,**compare(streams[a],streams[b],state)))
    guard()
    with (HERE/'lead.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=output[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
if __name__=='__main__': run(Path(sys.argv[1]))

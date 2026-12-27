"""Cross-check every ALGO lot decision against Claude and all 20 peaks against Copilot."""
from pathlib import Path
import math,sys,csv
from unittest.mock import patch
import engine, corr, claude63, copilot69
from results import grouped


def verify(inputs,data,work):
    lookup=corr.build(data)
    original=engine.allocate
    count=0
    def checked(a,b,n):
        nonlocal count
        answer=original(a,b,n)
        if answer!=claude63.allocate(a,b,n):
            raise ValueError('Claude mismatch')
        count+=1
        return answer
    with (work/'comparison.csv').open() as f:
        summary={(r['model'],r['era'],int(r['bp'])):r for r in csv.DictReader(f)}
    seen=set()
    with patch.object(engine,'allocate',checked):
        for model in engine.MODELS:
            with (work/(model+'.csv')).open() as f:
                rows=grouped(f)
            for case in engine.inputs(inputs):
                era,bp=case[:2]
                trades,_=engine.simulate(*case,model,lookup)
                for r,old in zip(trades,rows[era,bp],strict=True):
                    if {k:str(v) for k,v in r.items()}!=old:
                        raise ValueError('journal changed')
                peak=copilot69.peak((r['entry'],r['exit'],r['size']) for r in trades if r['symbol']=='ALGO')
                key=model,era,bp
                if not math.isclose(peak,float(summary[key]['peak_algo']),abs_tol=1e-6):
                    raise ValueError('peak mismatch')
                seen.add(key)
    if set(summary)!=seen or len(seen)!=20:
        raise ValueError('cases')
    print(count,'lot decisions and',len(seen),'peak exposures matched')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))

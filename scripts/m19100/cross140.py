"""Run with Claude's ref140.py on PYTHONPATH. Cross-check all long sales."""
from pathlib import Path
import json
import sys
import math
from ref140 import net, split
from exits140 import inputs, paths, replay, MODES, RULES, M, guard


def check(root):
    guard()
    longs,shorts,_=inputs(root)
    changes,_=paths(root,longs)
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    count=halves=0
    bars={r[0]:json.loads((root/f'm195/paths/{r[0]-5*M}.json').read_bytes()) for r in longs}
    for mode in MODES:
        for rule in RULES:
            for bp in (7,14):
                _,orders=replay(longs,shorts,changes,bp,mode,rule)
                for (side,start),parts in orders.items():
                    if side!='long':
                        continue
                    b=bars[start]
                    price=b[5]['open']
                    exits=[(end,round(size/price),b[5+(end-start)//M]['open']) for end,size,_ in parts]
                    q=sum(r[1] for r in exits)
                    if len(parts)==2:
                        halves+=1
                        if split(q)!=exits[0][1]:
                            raise ValueError('split')
                    funding=[(r['time'],r['open'],rates[r['time']]) for r in b if r['time'] in rates]
                    actual=sum(r[2] for r in parts)
                    if not math.isclose(actual,net(start,price,q,exits,funding,bp),abs_tol=1e-8,rel_tol=0):
                        raise ValueError((mode,rule,bp,start))
                    count+=1
    print(count,halves)


if __name__=='__main__':
    check(Path(sys.argv[1]))

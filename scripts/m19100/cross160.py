"""Rebuild profile weights and verify both methods with Claude's reference."""
import csv
import json
from pathlib import Path
import sys
from history import guard
from transfer120 import START,STEP,END
from profile160 import profile,area
import ref160


def check(root):
    guard(END)
    points=list(csv.DictReader(Path('profiles160.csv').read_text().splitlines()))
    checked=0
    for coin in sorted({p['coin'] for p in points}):
        folder='m193' if coin in ('ALGO','ETH') else 'm195transfer'
        bars=json.loads((root/folder/f'{coin}.json').read_bytes())['bars']
        for p in points:
            if p['coin']!=coin:
                continue
            d=int(p['decision'])
            guard(d)
            i=(d-START)//STEP
            for typical in (False,True):
                w=profile(bars[i-96:i],typical)[3]
                if area(w)!=ref160.area(w):
                    raise ValueError((coin,d,typical))
                checked+=1
    print(checked,'profiles reconciled')


if __name__=='__main__':
    check(Path(sys.argv[1]))

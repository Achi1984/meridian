"""Post hoc exposure control, not an investable size chosen in advance."""
from unittest.mock import patch
from pathlib import Path
import reserve
import csv,sys


def run(root,events):
    with open('reserve.csv') as f:
        target=next(float(r['avg_size']) for r in csv.DictReader(f)
                    if r['strategy']=='scaled_long' and r['bps']=='7')
    with patch.object(reserve,'RULES',('matched',)), patch.object(
            reserve,'policy',lambda rule,offensive:(1,target)):
        data=reserve.run(root,events)
    for r in data:
        r['size']=target
    return data


if __name__=='__main__':
    data=run(Path(sys.argv[1]),Path(sys.argv[2]))
    with open('control.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

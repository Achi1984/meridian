"""Supply standalone Claude reference on PYTHONPATH."""
import ref195,study195,short195,sys
from pathlib import Path
checked=set()
count=0

def check(key,audit,sat,shadow,flags):
    global count
    for t,data in audit.items():
        if (key['venue'],t) in checked:
            continue
        if ref195.pick(data)!=short195.pick(data):
            raise ValueError('short drift')
        checked.add((key['venue'],t))
    for r,flag in zip(sat,flags):
        if ref195.warn(r[0],shadow)!=flag:
            raise ValueError('warning drift')
        count+=1

if __name__=='__main__':
    study195.run(Path(sys.argv[1]),check)
    print(len(checked),count)

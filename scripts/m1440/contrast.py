"""Exploratory cross-samples. Keep separate from registered results."""
from trial40 import run,write,Path,sys
if __name__=='__main__':
    recent,early,extra=map(Path,sys.argv[1:])
    a,ac=run(early,early=True,other=extra)
    b,bc=run(recent,other=extra)
    write('contrast',a+b)
    write('missing',[x for x in ac+bc if x['status']!='ok'])

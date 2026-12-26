import study200,ref200,sys
from pathlib import Path

def check(fast,coin,prices,flags):
    if ref200.decide(fast,coin,prices)!=flags:
        raise ValueError('reference mismatch')

if __name__=='__main__':
    study200.run(Path(sys.argv[1]),check)

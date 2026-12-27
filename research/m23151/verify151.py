from pathlib import Path
import sys
from audit151 import audit
from reuse151 import run
from hours181 import usage
from fresh import fresh

if __name__=='__main__':
    root,out=map(Path,sys.argv[1:])
    detail=run(root,out,fresh,usage)
    print(audit(out,detail),'pairs reconstructed independently')

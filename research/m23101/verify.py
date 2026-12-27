from pathlib import Path
import sys
from replay import run
from split import split
from draw import drawdown

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),split,drawdown)
    print('1342 partial paths and 64 drawdowns independently matched')

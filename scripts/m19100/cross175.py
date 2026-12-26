"""Cross-check all closed-day selections against Claude's independent reference."""
from pathlib import Path
import sys
import ref175
from daily175 import select
from study175 import run


def check(audit):
    for t,rows in audit.items():
        if select(rows)!=ref175.select(rows):
            raise ValueError(t)
    print(len(audit),'daily pairs reconciled')


if __name__=='__main__':
    run(Path(sys.argv[1]),check)

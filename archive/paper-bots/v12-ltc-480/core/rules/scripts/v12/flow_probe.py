"""Independent reproduction of the fixed LS11 sample. Public data only."""
import json
from pathlib import Path
import sys
import flow


def main(shard):
    cases = json.loads(Path(__file__).with_name('ls11_evidence.json').read_text())['results']
    groups = {}
    for case in cases:
        at = case['at']
        day = (at-flow.BAR+flow.OFFSET)//flow.DAY
        groups.setdefault(day,[]).append(at)
    for day in sorted(groups)[shard::3]:
        rows = flow.refresh(groups[day],{})
        print('TAPE',json.dumps(rows,separators=(',',':')),flush=True)


if __name__=='__main__':
    main(int(sys.argv[1]))

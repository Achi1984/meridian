"""Only earlier log timestamps at fixed ECO120 +1s. No strategy simulation."""
import sys,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end120'))
import slices
def targets():
    with (root/'ALGO190.csv').open() as f:
        for x in csv.DictReader(f):
            yield 'ALGO',int(x['inputs_by_ms'])
if __name__=='__main__':
    slices.targets=targets
    slices.run(Path(sys.argv[1]),Path(sys.argv[2]))

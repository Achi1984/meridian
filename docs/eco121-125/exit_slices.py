"""Re-use ECO120 extraction with fixed exit event timestamps, no trading code."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end120'))
import slices
def exits():
    for x in slices.read('events40.json')['algo']:
        if x['leg']=='exit':yield 'ALGO',x['result']
    for x in slices.read('raw120/wld.json')['accounts']['baseline']['ledger']:
        yield 'WLD',x['exit_receipt_ms']
if __name__=='__main__':
    slices.targets=exits
    slices.run(Path(sys.argv[1]),Path(sys.argv[2]))

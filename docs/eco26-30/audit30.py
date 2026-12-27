"""Write a new offline-only demonstration directory from synthetic inputs."""
from pathlib import Path
import sys,json
import capital29,controls28
from recorder27 import SYMBOLS,fixture,record,restore,check

def demo(folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=False)
    results={}
    for symbol in SYMBOLS:
        path=folder/(symbol+'.jsonl')
        receipt=record(path,fixture(symbol))
        (folder/(symbol+'.receipt.json')).write_text(json.dumps(receipt,indent=2))
        states=restore(path,receipt)
        results[symbol]=dict(receipt=receipt,final=list(map(str,states[-1])))
    return results

def run(folder):
    examples=demo(folder)
    rows=controls28.targets()
    cap=capital29.run()
    for symbol,k in zip(SYMBOLS,('ALGO240','WLD')):
        selected=[r for r in rows if r['instrument']==symbol]
        check(len(selected)==cap['books'][k]['n']*2)
        examples[symbol].update(reference_count=len(selected),
            dates=sorted(set(r['utc_date'] for r in selected)),
            actual_execution=None,full_costs=None,external_approval=None,decision='BLOCKED')
    return dict(books=examples,capital=cap,state='LOCKED')

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2,default=str))

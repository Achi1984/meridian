"""Use original M19 checkout on PYTHONPATH, with offline data root as argument."""
from pathlib import Path
import csv,sys,json
import controls205 as old

def export(root):
    slow,fast=old.phases185.build(root)
    writer=csv.DictWriter(sys.stdout,'era bp base entry exit sleeve symbol size pnl'.split())
    writer.writeheader()
    details=[]
    for key,algo,ch,_,sat,_,_ in old.study195.runs(root,slow,fast):
        era,bp=key['venue'],key['bp']
        if era not in ('early','OKX') or key['period'] not in ('2022-23','2024-26'):
            continue
        def rows(x):
            return [r[:5] for r in x]
        details.append([era,bp,rows(algo),rows(sat),ch])
        original=old.study180.ledger
        def capture(*args):
            result=original(*args)
            for j in result[1]:
                writer.writerow(dict(j,era=era,bp=bp,base=base,size=j['size']/2,pnl=j['pnl']/2))
            return result
        try:
            old.study180.ledger=capture
            for base in ('algo_half','183_half'):
                old.book(algo,sat,ch,bp,base=='183_half',True)
        finally:
            old.study180.ledger=original
    Path(sys.argv[2]).write_text(json.dumps(details,allow_nan=False))

if __name__=='__main__':
    export(Path(sys.argv[1]))

"""Only ledger accounting and displayed quotes. No new historical trades."""
import sys,csv,json
from pathlib import Path
from decimal import Decimal as D
from statistics import median
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'end190'))
from loss190 import journals,check,same
def csvrows(p):
    with (root/p).open() as f:return list(csv.DictReader(f))
def summary():
    rows=list(journals())
    check(len(rows)==76)
    accounts=csvrows('verify185/ranking.csv')
    check(len(accounts)==21)
    out={}
    for a in [*accounts,dict(account='all',net='-642.08914696863860967')]:
        k=a['account']
        part=[r for r in rows if k=='all' or r['account']==k]
        if not part:continue
        net=sum(x['net'] for x in part)
        same(net,D(a['net']))
        fee=sum(x['fees'] for x in part)
        debit=sum(max(0,x['funding']) for x in part)
        credit=sum(max(0,-x['funding']) for x in part)
        out[k]=dict(count=len(part),fees=fee,funding_debit=debit,funding_credit=credit,
                    reported=net,stress_before_overhead=net-fee-debit,full_cost=None)
    spec=json.loads((root/'l235/ALGO-spec.json').read_bytes())['data'][0]
    check(spec['instId']=='ALGO-USDT-SWAP' and spec['ctValCcy']=='ALGO' and D(spec['ctVal'])==10)
    quotes=csvrows('ALGO195.csv')
    depth=[D(x['ask'])*D(x['ask_lots'])*10 for x in quotes if x['book_ms']]
    check(len(quotes)==11 and len(depth)==9)
    return dict(accounts=out,top_ask_usdt=dict(min=min(depth),median=median(depth),max=max(depth),
        count_ge_1000=sum(x>=1000 for x in depth)),approval=False)
if __name__=='__main__':print(json.dumps(summary(),default=str,indent=2))

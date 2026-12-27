"""ECO72 independent cross-foot. No market data or order calls.
Amounts are USDT. Sums are bookkeeping comparisons, not portfolios.
The archived costs extract supplies 14 matched single accounts only.
"""
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
def verified(name,digest):
    raw=(ROOT/name).read_bytes()
    if sha256(raw).hexdigest()!=digest:raise ValueError('snapshot changed: '+name)
    return raw.decode('utf-8-sig')

def check(cond,label):
    if not cond:raise ValueError(label)

def near(a,b):
    return abs(a-b)<=D('0.00000003')

def reconcile(report,extract):
    lookup={r['branch']:r for r in extract}
    source=report['accounts']
    keys={r['branch'] for r in source}
    check(len(lookup)==len(extract)==len(source)==len(keys) and keys==lookup.keys(),'scope')
    rows=[]
    for a in source:
        name=a['branch']
        b=lookup[name]
        family=a['family']
        check(a['role']==b['role'] and a['health']=='fresh',name)
        check(a['observed_ms']<=report['as_of_ms']<1798758000000,name)
        pnl=a['equity_usdt']-a['initial_usdt']
        realized=a['realized_net_usdt']
        check(near(pnl,a['total_net_usdt']) and (a['open'] or near(pnl,realized)),name)
        check(a['closed'] or near(realized,0),name)
        oldnet,oldfees,oldfund,oldgross=[D(b[k+'_USDT']) for k in ('net','fees','funding_cashflow','gross')]
        check(near(oldnet,oldgross-oldfees+oldfund),name)
        same=(int(b['open'])==a['open'] and int(b['closed'])==a['closed'] and near(oldnet,pnl))
        fees=a['reported_cost_usdt']
        cashflow=a['reported_funding_usdt']
        if family=='single':
            check(fees is None and cashflow is None and same and a['open']==0,name)
            fees,cashflow=oldfees,oldfund
            provenance='matched_extract'
        else:
            check(family in {'basket','maker','young','phase','mr'} and fees is not None and cashflow is not None,name)
            if family!='mr':cashflow=-cashflow
            if family in ('basket','maker'):
                check(near(cashflow,oldfund) and near(realized,oldnet) and int(b['closed'])==a['closed'],name)
            if same:check(near(fees,oldfees) and near(cashflow,oldfund),name)
            provenance='reported'
        check(fees>=0,name)
        rows.append(dict(branch=name,role=a['role'],closed=a['closed'],open=a['open'],
            realized=realized,marked=pnl,open_component=pnl-realized if a['open'] else D(0),
            fees=fees,funding_cashflow=cashflow,inferred_pre_cost=pnl+fees-cashflow,
            provenance=provenance,extract_same_snapshot_values=same))
    def summarize(items):
        totals={k:sum(r[k] for r in items) for k in ('closed','open','realized','marked','open_component','fees','funding_cashflow','inferred_pre_cost')}
        check(near(totals['open_component']+totals['realized'],totals['marked']),'summary')
        return dict(accounts=len(items),**totals,positive_closed=sum(r['realized']>0 for r in items),
                    positive_marked=sum(r['marked']>0 for r in items))
    return dict(utc=datetime.fromtimestamp(report['as_of_ms']/1000,timezone.utc).isoformat(),
                all=summarize(rows),paper=summarize([r for r in rows if r['role']=='paper']),
                forward=summarize([r for r in rows if r['role']=='forward']),
                matched_extract=sum(r['provenance']=='matched_extract' for r in rows),
                changed=[r['branch'] for r in rows if not r['extract_same_snapshot_values']],rows=rows)

def run():
    report=json.loads(verified('current75/report.json','7eaf7ed76ddd58db8aebd571d67d6fa0612acb5dd1b0dfaa933334ab390cd39e'),parse_float=D)
    extract=list(csv.DictReader(verified('input/costs.csv','ad1387f06d5f410977b5a2da38e2d24b2ee0dc3575b2a6c8339e2e622f7b9cb1').splitlines()))
    return reconcile(report,extract)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))

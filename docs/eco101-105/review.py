"""Offline attestation, no approval path. No access to observation-year data."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
import json,csv,hashlib,sys
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'raw105/freeze-183'
O=ROOT/'raw105/obs'
sys.path[:0]=[str(F),str(O)]
import verify,horizon,blind
def need(test,why):
    if not test:raise ValueError(why)
def read(p):return json.loads((ROOT/p).read_bytes(),parse_float=D)
def check_scope(rows):
    ids=set('execution paths funding pressure strength interest phase conversion benchmark actions'.split())
    need(len(rows)==10 and {r['id'] for r in rows}==ids,'inventory')
    need(all(r['access']=='blocked' and r['availability']=='unverified' for r in rows),'unvalidated status')
def boundary(published,received,stored):
    need(all(type(v)==int for v in (published,received,stored)) and
         0<published<=received<=stored<1796083200000,'development cutoff')
def verify_controls():
    need(verify.check(F,ROOT/'raw105/src')==50,'freeze')
    blind.require_locked()
    f=read(F/'freeze.json')
    need(f['state']=='LOCKED' and f['owner_approval'] is None and f['K'] is f['required_days'] is None and
        all(f[k] is False for k in ('ingest','orders','interim_performance','parameter_selection','confirmatory')),'lock')
    rows=list(csv.DictReader((O/'sources.csv').read_text().splitlines()))
    check_scope(rows)
    return dict(blocked=len(rows),unselected=[r['id'] for r in rows if r['provider']=='unselected'])
def reconcile():
    out=read('ind105.json')['closed_2026']
    report=read('raw105/report.json')
    acc=report['accounts']
    need(len(acc)==len({x['branch'] for x in acc})==25 and report['as_of_ms']<1798758000000 and
         not report['capture_failed'],'scope')
    total=0
    for a in acc:
        x=out.get(a['branch'],{'net':'0','trades':0})
        need(x['trades']==a['closed'] and abs(D(x['net'])-a['realized_net_usdt'])<D('1e-8'),'account')
        total+=D(x['net'])
    r=read('depth105.json')['rows']
    g=read('gate60.json')['rows']
    need(len(g)==len(r)==4,'book count')
    for x,y in zip(r,g):
        for k,j in [('t','reference'),('lots','lots'),('buy','entry_ts'),('sell','exit_ts'),('debit','debit'),
                    ('stress_debit','stress_debit'),('net','net'),('funding_paid','funding')]:
            need(D(x[k])==D(y[j]),'depth '+k)
        need(D(x['stress_net'])-max(0,D(x['funding_paid']))==D(y['stress']),'ECO60 funding stress')
    need((ROOT/'reproduction105.json').read_bytes()==(ROOT/'raw105/verification-183/result.json').read_bytes(),'private reproduction')
    return dict(closed=sum(a['closed'] for a in acc),net=total,marked=sum(a['total_net_usdt'] for a in acc),
                within_budget=sum(D(x['debit'])<=1000 for x in r),stress=sum(D(x['stress_debit'])<=1000 for x in r))
def costs():
    return [{'capital':c,'annual_usd':a,'break_even_pct':100*D(a)/c} for c in (1000,10000,50000) for a in (60,660)]
def run():
    return dict(sources=verify_controls(),independent=reconcile(),days=read('coverage105.json'),
                design_minimum={str(p*5):horizon.minimum(178,p)[:2] for p in (13,12,11)},
                costs=costs(),observation=False,activation=False,external_signoff=False)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))

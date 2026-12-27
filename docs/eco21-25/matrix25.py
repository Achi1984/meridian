"""Time evidence only. No market prices enter the synthetic simulator."""
import sys,json
from pathlib import Path
import archive23,costs24
from replay import assess,require
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end20'))
import reconcile

def matrix():
    archive=archive23.run()
    raw=reconcile.run()
    require(json.loads(json.dumps(raw))==json.loads((ROOT/'diagnosis.json').read_text()))
    out={}
    for b,x in raw['books'].items():
        algo=b=='v12-algo-240'
        symbol='ALGO' if algo else 'WLD'
        proof=archive['books'][symbol]
        rows=[]
        for i,r in enumerate(x['rows']):
            start=reconcile.ms(r['start_utc'])
            span=reconcile.ms(r['end_exclusive_utc'])-start
            label=assess('TEST_'+symbol,r['side'],r['delay_ms'],r['exit_delay_ms'],span,r.get('same_bar',False))
            pair=proof['nearest'][2*i:2*i+2]
            require([v['operational_utc'] for v in pair]==[r['seen_utc'],r['exit_evidence_utc']])
            rows.append(dict(start=r['start_utc'],entry=r['seen_utc'],exit=r['exit_evidence_utc'],
                             entry_bar_received=r.get('bar_received'),state=label,
                             after_bar=r.get('after_open_bar'),offsets_ms=[v['delta_ms'] for v in pair]))
        complete=sum(r['state']=='SYNTHETIC_ONLY' for r in rows)
        out[symbol]=dict(rows=rows,synthetic_cases=complete*3,unresolved=len(rows)-complete,
                         snapshots=proof['snapshots'],min_gap_ms=proof['min_abs_ms'],
                         matched_pairs=0,net_executable=None,external_review=None,decision='BLOCKED')
    return dict(books=out,costs=costs24.allocate([]),state='LOCKED')

if __name__=='__main__':print(json.dumps(matrix(),indent=2))

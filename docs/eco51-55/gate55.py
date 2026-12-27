"""Audit whether the modeled price was even observed after signal reception."""
from sizing53 import D,load,check,json,ROOT
from wld51 import ticks,pinned
from costs54 import run as costs

def run():
    data=load('sizes53.json','e2c780f5ec66f656131ff6e36b0dbd22c4fa67f31552ad3d886125a282191569')
    stops=load('wld51.json','d5e1477e62d5317a8c46b0bf28b20dbfbb9608d2a9992c602bb984b8aae3b583')
    pins={name:h for h,name in map(str.split,pinned(ROOT/'tape40.sha256','ed8f7a0432ea1e03b5633eabfb92d521ea92cab9938453155321aefae8db2100').decode().splitlines())}
    for st in stops:
        a=data['WLD']['rows'][st['n']-1]
        check(a['first_ts']==st['open_print'] and a['logged']==st['signal_observed'])
        prices=[p for _,_,p in ticks(st['signal_observed']+1,st['stop_time'],pins)]
        check(len(prices)==st['print_count'])
        st.update(low=min(prices),high=max(prices),at_or_better=sum(st['side']*(p-D(st['paper_entry']))<=0 for p in prices))
    rows=data['ALGO']['rows']
    grid={d:{k:sum(r['early'][d][k] for r in rows) for k in rows[0]['early'][d]} for d in rows[0]['early']}
    return dict(state='LOCKED',grid=grid,stops=stops,costs=costs(),confirmed_fills=None)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))

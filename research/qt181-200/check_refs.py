from replay import inputs, scan, trades, evaluate
import numpy as np
from stream_ref import Filter
import replay_ref
for year in (2024,2026):
    daily,m,bars,rates=inputs(year)
    ref=Filter()
    events,states=scan(year,daily,bars)
    np.testing.assert_array_equal(states,[ref.push(x) for x in daily])
    first=bars.index.get_loc(f'{year}-01-01 00:00:00')
    idx=replay_ref.entries(bars.to_dict('records'),first,len(bars)-11)
    d=trades(year,daily,m,bars,rates)
    np.testing.assert_array_equal(d.time.values,bars.index[idx].values)
    for result in evaluate(d,year):
        g=d if result['arm']=='all' else d[d.eligible]
        value=replay_ref.result(list(zip(g.entry_px,g.exit_px,g.funding)),result['bp'])
        np.testing.assert_allclose(value,1000+10*result['pct'],atol=1e-8,rtol=0)
    print(year,len(states),len(idx),'4 final values confirmed')

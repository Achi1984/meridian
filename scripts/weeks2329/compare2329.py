"""Optional independent check using Claude's patch from #2330."""
import pandas as pd
from scripts.concentration_audit.audit import circular_block_bootstrap,top_k_stress
x=pd.read_csv('trades2329.csv')
a=pd.read_csv('coverage.csv')
for side,t in x.groupby('side'):
    w=t.groupby('day').net.sum()
    gaps=set(a.loc[(a.side==side)&a.reason.notna(),'day'])
    calendar=[None if d in gaps else w.get(d,0.) for d in pd.date_range('2021-12-01','2026-11-30',freq='W-MON').strftime('%Y-%m-%d')]
    s=pd.read_csv('summary2329.csv')
    r=s[(s.side==side)&(s.block=='all')&(s.rule=='base')].iloc[0]
    share=100*top_k_stress(calendar)['share_top_k']
    assert abs(r.top5-share)<.0001
    print(side,share,circular_block_bootstrap(calendar))

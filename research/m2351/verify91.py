from pathlib import Path
import sys
import pandas as pd
import numpy as np
import account91,claude61,copilot91

out=Path(sys.argv[1])
g=pd.read_csv(out/'events.csv')
tracks=np.load(out/'tracks.npy')
for r,(n,p,v) in zip(g.itertuples(),tracks,strict=True):
    if claude61.exit_step(n.tolist(),p.tolist(),v.tolist())!=r.dynamic_step:
        raise ValueError(('dynamic mismatch',r.entry))
account91.run(out,copilot91.select)
a=pd.read_csv(out/'accounts.csv')
if len(a)!=96 or a.no_cash.sum():
    raise ValueError('unexpected account population or cash constraint')
def reference(df):
    return df.query("model=='base'").set_index(['market','bp']).sort_index()[['net','dd15']]
prior=reference(pd.read_csv(Path(__file__).resolve().parents[1]/'m23/variants.csv'))
cur=reference(a[a.slots==1])
pd.testing.assert_frame_equal(cur,prior,atol=1e-6,rtol=0.)
print(len(g),'exit matches,',len(a),'allocation matches,',len(cur),'baselines reproduced')

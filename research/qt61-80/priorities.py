"""Data eligibility plus separate sensitivity using unchanged QT51–55 proxies."""
import json
from pathlib import Path
import numpy as np
from stability import read,quarters,blocks


def report():
    p=read('proxies.csv','3aec24ef61c996682112463014c02ea97733c45d40a0194fda4c1c3b46090d15')
    j=json.loads(Path('../qt41-60/joint.json').read_text())
    if (len(p)!=9 or not p.start.is_monotonic_increasing or p.start.duplicated().any()
            or abs(p.model.sum()-j['paper']['net'])>1e-7):
        raise ValueError('check ALGO ledger')
    if j['mt']['financing_cells']!=[0,135] or j['mt']['corrected_net'] is not None:
        raise ValueError('review MT')
    samples=blocks(len(p),2000)
    out={}
    for col in ['model','proxy7','proxy14']:
        x=p[col].to_numpy()/1000
        q=quarters(x[samples])
        out[col]=dict(n=len(p),zero_pct=100*np.mean(q==0),ceiling_pct=100*np.mean(q==.25))
    return dict(algo_sensitivity=out,algo_forward_size=None,mt=j['mt'],
                common_portfolio_with_paper=None)


if __name__=='__main__':
    Path('priorities.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n')

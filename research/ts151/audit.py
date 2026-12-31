"""TS38–40. Paired diagnostics, never auto-promote a result."""
import numpy as np
import pandas as pd
from residual import summary


def compare(weekly):
    if set(weekly.model) != {'raw', 'residual'}:
        raise ValueError('unpaired controls')
    rank = summary(weekly).set_index('model')
    pnl = weekly.pivot(index='entry', columns='model', values='net').sort_index()
    if pnl.isna().any().any():
        raise ValueError('unpaired weeks')
    edge = (pnl.residual - pnl.raw).to_numpy()
    out = {'weeks':len(edge), 'mean_edge_bp':edge.mean()*10000,
           'end_advantage_usd':rank.end_usd.residual-rank.end_usd.raw,
           'review':'insufficient_weeks'}
    if len(edge) >= 52:
        # Fixed 4-week circular block bootstrap, paired, without variable window selection.
        rng = np.random.default_rng(3243)
        starts = rng.integers(len(edge),size=(10000,(len(edge)+3)//4))
        idx = ((starts[:,:,None] + np.arange(4)) % len(edge)).reshape(10000,-1)
        means = edge[idx[:,:len(edge)]].mean(axis=1)
        low, high = np.quantile(means,[.025,.975])*10000
        out.update(low_bp=low,high_bp=high)
        r = rank.loc['residual']
        passes = (low > 0 and out['end_advantage_usd'] > 0 and
                  min(r.end_usd,r.stress_usd,r.without_best5_usd)>1000)
        out['review'] = 'independent_review_required' if passes else 'no_evidence'
    return pd.DataFrame([out])

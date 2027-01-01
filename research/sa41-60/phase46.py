"""SA46–50. Phase labels use only the unsized RE81 history through yesterday.
The initial purchase is separate. All later costs stay with the net interval.
Dropping intervals is a dependence diagnostic, not a trading rule.
"""
from pathlib import Path
from hashlib import sha256
import numpy as np
import pandas as pd
from sa_re import orders, simulate, NAMES, BASE, DIGEST


def classify(raw):
    change = raw.pct_change(63, fill_method=None)
    vol = raw.pct_change(fill_method=None).rolling(20).std(ddof=1)
    prior = vol.expanding().median().shift()
    labels = pd.Series(np.where(change > 0, 'up', 'nonpositive'), index=raw.index)
    labels += np.where(vol > prior, '_high', '_normal')
    return labels.where(change.notna() & vol.notna() & prior.notna()).shift()


def analyze(p, fee):
    weights = orders(p)
    nav = pd.DataFrame({name: simulate(p[name], weights[name], fee)[0] for name in NAMES})
    ret = nav.pct_change(fill_method=None).iloc[1:]
    phase = classify(p.RE81).reindex(ret.index)
    if phase.isna().any() or ret.isna().any().any():
        raise ValueError('incomplete phase coverage')
    log = np.log1p(ret.RE134) - np.log1p(ret.RE81)
    opening, end = nav.iloc[0], nav.iloc[-1]
    initial = np.log(opening.RE134/opening.RE81)
    full = np.log(end.RE134/end.RE81)
    rows = []
    for name in sorted(phase.unique()):
        selected = phase.eq(name)
        rest = opening * (1+ret.loc[~selected]).prod()
        rows.append(dict(phase=name, intervals=int(selected.sum()),
                         mean_diff_bp=10000*(ret.RE134-ret.RE81)[selected].mean(),
                         relative_log_bp=10000*log[selected].sum(),
                         omit134=rest.RE134, omit81=rest.RE81,
                         omit_gap_usd=rest.RE134-rest.RE81))
    np.testing.assert_allclose(initial+sum(r['relative_log_bp'] for r in rows)/10000,
                               full, atol=1e-12,rtol=0)
    return rows, dict(intervals=len(ret), opening_cost134=BASE-opening.RE134,
                      opening_cost81=BASE-opening.RE81, opening_log_bp=initial*10000,
                      full_log_bp=full*10000, end134=end.RE134, end81=end.RE81,
                      gap_usd=end.RE134-end.RE81)


def report():
    path=Path('daily.csv.gz')
    if sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('TS61 snapshot')
    rows, totals = [], []
    for key,g in pd.read_csv(path,parse_dates=['date']).groupby(['era','cost','lag']):
        attrs=dict(zip(['era','cost','lag'],key))
        parts,total=analyze(g.set_index('date')[NAMES],{'base':.001,'stress':.0025}[key[1]])
        rows.extend(dict(**attrs,**r) for r in parts)
        totals.append(dict(**attrs,**total))
    return pd.DataFrame(rows), pd.DataFrame(totals)


if __name__=='__main__':
    for frame, file in zip(report(), ['phases.csv','phase_summary.csv']):
        frame.to_csv(file,index=False,float_format='%.10f')

"""Report screening tests, never change any bot."""
import pandas as pd
import numpy as np

def gates():
    s=pd.read_csv('scores.csv')
    mix=s[s.coin=='Mix']
    base=mix[(mix.rule=='baseline')&(mix.mins==60)]
    out=[]
    for r in mix.itertuples():
        if r.rule=='baseline' and r.mins!=30: continue
        control=base[(base.era==r.era)&(base.bp==r.bp)]
        # 11 bp and 24 bp are sensitivities without a matching 60m run.
        delta=r.net-control.net.item() if len(control) else np.nan
        out.append((r.era,r.rule,r.bp,r.maker_bp,r.fraction,r.n>=30,
                    min(r.net,r.no5,r.no5weeks)>0,delta,r.rule!='maker'))
    df=pd.DataFrame(out,columns='era rule bp maker_bp fraction enough positive_stress improvement_vs_60 not_fill_dependent'.split())
    df.to_csv('screen.csv',index=False)
    assert not (df.positive_stress & df.enough & (df.improvement_vs_60>0) & df.not_fill_dependent).any()
    f=pd.read_csv('transfer.csv')
    # Constant all-in costs on both sides. Undo simulated 1 bp before solving.
    rows=[]
    for r in f[(f.bp==1)&(f.n>0)].itertuples():
        log_ratio=np.log1p(r.net/1000)/r.n+np.log(10001/9999)
        rows.append((r.symbol,r.start,r.end,r.model,r.n,10000*np.tanh(log_ratio/2)))
    pd.DataFrame(rows,columns='symbol start end rule n break_even_bp'.split()).to_csv('external_edge.csv',index=False)

if __name__=='__main__':
    gates()

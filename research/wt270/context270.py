"""Descriptive context of all WT240 trades. Never select by future outcomes."""
from loss270 import ROOT,ms,BAR,fixture
from review270 import write,utc
import json

def describe():
    prior=ROOT/'wt240'
    data=json.loads((prior/'inputs.json').read_text())
    known=json.loads((prior/'archives.json').read_text())
    assert all(data['sources'].get(key)==h for key,h in known.items())
    bars,btc,oi=data['bars'],data['btc'],data['oi']
    origin=ms('2026-11-30T00:00:00+00:00')
    out=[]
    for r in fixture():
        k=(r['t']-origin)//BAR
        assert bars[k][0]==r['p'] and r['exit']>r['t']
        d=r['d']
        before,after=[d*(2*bars[i][5]/bars[i][4]-1) for i in [k-2,k-1]]
        oi_change=oi[str(k-1)]/oi[str(k-2)]-1
        btc_change=btc[k-1][3]/btc[k-97][3]-1
        assert before>0 and before>after and oi_change<0 and btc_change>0
        out.append(dict(entry=utc(r['t']),status=r['model'],direction=d,btc24_pct=100*btc_change,
                        oi_pct=100*oi_change,pressure_start=before,pressure_next=after,
                        confirmation_pct=d*(bars[k-1][3]/bars[k-2][3]-1)*100,
                        first_15m_pct=d*(bars[k][3]/r['p']-1)*100))
    return out

if __name__=='__main__':write('context.csv',describe())

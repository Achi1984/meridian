"""Descriptive decomposition with matched positions. No extra strategy or retuning."""
import pandas as pd
def run():
    x=pd.read_csv('ledger_joint.csv')
    y=pd.concat([pd.read_csv('ledger_'+k+'.csv') for k in ('S60','L90')])
    m=x.merge(y,on=['day','coin','side'],how='outer',indicator=True,validate='one_to_one')
    assert (m._merge=='both').all()
    assert (m.minutes_x==m.minutes_y).all()
    assert (m.net_x/m.amount_x-m.net_y/m.amount_y).abs().max()<1e-7
    m['size_effect']=(m.amount_x-m.amount_y)*m.net_y/m.amount_y
    assert abs(m.net_x.sum()-m.net_y.sum()-m.size_effect.sum())<1e-5
    m.groupby('side').agg(n=('coin','size'),solo=('net_y','sum'),joint=('net_x','sum'),
        size_effect=('size_effect','sum'),nominal_solo=('amount_y','sum'),
        nominal_joint=('amount_x','sum')).to_csv('sizing.csv',float_format='%.8f')
if __name__=='__main__': run()

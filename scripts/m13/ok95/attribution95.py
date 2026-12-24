"""Descriptive decomposition of preregistered exclusions. No new signals."""
from pathlib import Path
import pandas as pd
from study95 import save,KEY

def main():
    data=pd.concat(pd.read_csv(p,dtype={'mode':str}) for p in sorted(Path('.').glob('detail*.csv')))
    base=data[(data.bp==10)&(data['mode']=='base')]
    mix=pd.concat(pd.read_csv(f'../ok85/ledger{i}.csv') for i in range(7))
    mix=mix.query('share==0.5 and status=="proxy" and bp==10')
    rows=[]
    for mode in ['91','92']:
        cut=data[(data.bp==10)&(data['mode']==mode)&(data.reason!='take')]
        cut=cut.merge(mix[KEY+['amount']],on=KEY,validate='one_to_one')
        for r in cut.itertuples():
            if mode=='91':
                slow=r.recent<r.earlier/2
                small=r.amount>r.recent/100
                if not (slow or small): raise ValueError('exclusion')
                cause='both' if slow and small else 'slow' if slow else 'capacity'
            else:
                partner=base[(base.coin==r.coin)&(base.venue!=r.venue)]
                if len(partner)!=1 or partner.day.iloc[0]>r.day: raise ValueError('partner')
                cause='same_time' if partner.day.iloc[0]==r.day else 'later'
            rows.append(dict(mode=mode,venue=r.venue,coin=r.coin,day=r.day,cause=cause,
                             amount=r.amount,recent=r.recent,earlier=r.earlier,skipped_net=r.reference))
    frame=pd.DataFrame(rows)
    save(frame,'skipped')
    print(frame.groupby(['mode','cause']).skipped_net.agg(['count','sum']))

if __name__=='__main__': main()

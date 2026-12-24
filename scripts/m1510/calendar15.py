import pandas as pd
def build():
    base=pd.read_csv('../m14100/flags.csv')[['coin','day']].rename(columns={'day':'signal'})
    x=base.merge(pd.read_csv('../m1505/jobs.csv'),how='left',on='coin',validate='one_to_one')
    assert len(x)==549 and (x.binance.isna()|(x.signal==x.binance)).all()
    x['bn_start']=pd.to_datetime(x.signal)-pd.Timedelta(days=30)
    x['ok_age']=(pd.to_datetime(x.signal)-pd.to_datetime(x.launch)).dt.days.astype('Int64')
    x['earliest_d30']=x[['signal','day']].dropna().min(axis=1)
    x['status']='unmapped'
    for mask,key in [(x.ok_age>0,'prior'),(x.ok_age==0,'same_day'),(x.ok_age<0,'later')]:
        x.loc[mask,'status']=key
    return x
if __name__=='__main__':
    x=build()
    print(pd.crosstab(x.status,x.official.fillna(-1)))
    x.drop(columns=['source','binance']).to_csv('calendar.csv',index=False)
    x[x.status=='prior'][['inst','coin','signal']].rename(columns={'signal':'day'}).to_csv('jobs.csv',index=False)

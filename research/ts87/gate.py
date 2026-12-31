"""TS89 settlement gate. No weekly return without matching archived funding calendars."""
import sys
import numpy as np
from replay import ROOT,END,DAY,D,read_panel,choose,pd,settle,Path
H=3600000

def check_leg(a,b,events,archive=None):
    e=events.sort_values('utc')
    if (e.empty or e.utc.duplicated().any() or (e.utc%H!=0).any()
            or (e.utc-e.time).abs().max()>=60000
            or not np.isfinite(e[['rate','mark']]).all().all() or e.mark.min()<=0):
        raise ValueError('bad funding')
    gaps=np.diff(np.r_[a,e.utc])
    if not np.isin(gaps,[H,2*H,4*H,8*H]).all() or e.utc.iloc[-1]!=b:
        raise ValueError('unexplained gaps or missing boundary')
    result={'slots':len(e),'max_gap_h':int(gaps.max()/H),
            'intervals_h':'/'.join(str(int(x/H)) for x in sorted(set(gaps))),
            'archive_match':False}
    if archive is not None:
        m=archive.copy()
        m['utc']=(m.calc_time/H).round().astype('int64')*H
        m=m[(a<m.utc)&(m.utc<=b)].sort_values('utc')
        if ((m.utc-m.calc_time).abs().max()>=60000
                or not np.array_equal(m.utc,e.utc)
                or not np.array_equal(m.last_funding_rate,e.rate)
                or not np.array_equal(m.funding_interval_hours*H,gaps)):
            raise ValueError('unreconciled calendar')
        result['archive_match']=True
    return result

def check(folder=None):
    prices,volumes=read_panel()
    picks=choose(prices,volumes)
    u=pd.read_csv(ROOT/'universe.csv').set_index('symbol')
    f=pd.read_csv(ROOT/'funding.csv',float_precision='round_trip')
    archives={}
    if folder is not None:
        for s in f.symbol.unique():
            archives[s]=pd.read_csv(folder/(s+'-fundingRate-2026-12.zip'),float_precision='round_trip')
    legs=[]
    weeks=[]
    for (date,model),g in picks.groupby(['entry','model']):
        a=int(date.timestamp()*1000)
        b=a+7*D
        paid={}
        for s in g.symbol:
            live=int(u.loc[s,'onboardDate'])<=a<int(u.loc[s,'deliveryDate'])
            if not live or int(u.loc[s,'deliveryDate'])<=min(b,END) or prices.loc[date:date+7*DAY,s].isna().any():
                raise ValueError('delisting or missing price, do not replace')
            leg=dict(entry=str(date.date()),model=model,symbol=s,entry_open=prices.loc[date,s],
                     active_at_entry=live,complete_week=b<=END)
            if b<=END:
                e=f[(f.symbol==s)&(a<f.utc)&(f.utc<=b)]
                leg.update(check_leg(a,b,e,archives.get(s)))
                paid[s]=(e.rate*e.mark).sum()
            legs.append(leg)
        if folder is not None and b<=END:
            w=g.set_index('symbol').weight
            q=prices.loc[date,w.index]
            result=settle(w,prices.loc[date+7*DAY,w.index]/q,pd.Series(paid)/q)
            weeks.append(dict(entry=str(date.date()),model=model,**result))
    return pd.DataFrame(legs),pd.DataFrame(weeks)

if __name__=='__main__':
    legs,weeks=check(Path(sys.argv[1]) if len(sys.argv)>1 else None)
    if weeks.empty:
        legs.to_csv(ROOT/'legs.csv',index=False)
        print('UNVERIFIED · no matching monthly archives supplied. No PnL.')
    else:
        print(weeks.to_csv(index=False))

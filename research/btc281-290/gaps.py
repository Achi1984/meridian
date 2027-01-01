from frozen280 import pd,Path,read

def gaps(f):
    a=read(f)
    t=pd.Timestamp(f.stem[-7:]+'-01')
    ix=pd.date_range(t,t+pd.offsets.MonthBegin(),freq='min',inclusive='left')
    return sorted(set(ix.difference(a.index).date))

def daily(name,day):
    s=name.split('-')[0]
    return f'daily/klines/{s}/1m/{s}-1m-{day}.zip'

def repair(files,missing,path):
    for name,dates in missing.items():
        a=read(files[name])
        for day in dates:
            b=read(files[Path(daily(name,day)).name])
            ix=pd.date_range(day,periods=1440,freq='min')
            if not b.index.equals(ix):
                raise ValueError(day)
            common=a.index.intersection(ix)
            pd.testing.assert_frame_equal(a.loc[common],b.loc[common],check_dtype=False,check_exact=True)
            a=pd.concat([a,b.loc[ix.difference(common)]])
        a=a.sort_index()
        a.insert(0,'ms',a.index.asi8//1000000)
        files[name]=path/name
        a.to_csv(files[name],index=False,compression='zip')


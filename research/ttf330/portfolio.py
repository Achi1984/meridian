"""Known development sample only. No interpolation across December."""
from audit import *

def panel(bp):
    m=pd.read_csv('market330.csv',index_col=0,parse_dates=[0])
    re=pd.read_csv('re134.csv',index_col=0,parse_dates=[0])
    t=pd.read_csv('nav.csv',index_col=0,parse_dates=[0])[str(bp)]
    r=t.resample('W-SUN').last().pct_change()
    r.index-=pd.Timedelta(days=6)
    suffix='' if bp==7 else '3'
    x=pd.DataFrame(dict(TTF135=r,ALGO=m.ALGO if not suffix else m.ALGO3,
                        WLD=m.WLD if not suffix else m.WLD3,RE134=re['base' if bp==7 else 'stress']),index=m.index)
    expected=pd.DatetimeIndex([d for y in range(2024,2027) for d in pd.date_range(f'{y}-01-01',periods=47,freq='W-MON')])
    if not expected.equals(x.index) or x.isna().any().any():
        raise ValueError('incomplete')
    x.index+=pd.Timedelta(days=6)
    return x,m.open_start.notna()

def main():
    report={}
    weights=[]
    for bp in (7,21):
        x,opened=panel(bp)
        for year,f in x.groupby(x.index.year):
            key=str(bp)+'_'+str(year)
            block=report[key]=dict(carried=int(opened[opened.index.year==year].iloc[26:].sum()))
            for cols in [['TTF135'],['TTF135','ALGO'],['TTF135','WLD'],['TTF135','RE134'],list(f)]:
                block['+'.join(cols)]=compare(f[cols],bp/10000)
            for i in range(26,len(f)):
                a=f.iloc[i-26:i]
                weights.append(dict(bp=bp,known_through=str(a.index[-1].date()),
                                    week_end=str(f.index[i].date()),**dict(zip(f.columns,kelly(a.values)))))
    pd.DataFrame(weights).to_csv('weights.csv',index=False)
    Path('joint.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    main()

"""Private inventory comparison. Never commit generated account reports."""
import pandas as pd
def audit(previous,current):
    def read(path):
        df=pd.read_csv(path,sep=';',decimal=',',dtype={'Gruppe':str,'Konto':str})
        df=df[~df.Gruppe.str.startswith('20 ')].copy()
        df['ts']=pd.to_datetime(df['Datenstand UTC'],utc=True,format='mixed',errors='coerce')
        if (df.ts.dt.year>=2027).any(): raise ValueError('reserved')
        return df.set_index(['Gruppe','Konto'],verify_integrity=True)
    b,a=map(read,[previous,current])
    if set(a.index)!=set(b.index): raise ValueError('coverage changed')
    b=b.reindex(a.index)
    a['hours_advanced']=(a.ts-b.ts).dt.total_seconds()/3600
    a['new_closes']=a['Abschlüsse']-b['Abschlüsse']
    a['reported_costs']=a['Kosten laut Quelle'].notna()&a['Funding laut Quelle'].notna()
    a['balance_gap']=(a.Wert-a.Startkapital-a.Netto).abs()
    return a
if __name__=='__main__':
    import sys
    audit(*sys.argv[1:]).to_csv(sys.stdout)

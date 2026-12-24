"""Post-hoc attribution. Dropping small closes is not a trading rule."""
import pandas as pd
from study85 import metrics,save

def main():
    data=pd.concat([pd.read_csv(f'ledger{i}.csv') for i in range(7)],ignore_index=True)
    data=data[data.status=='proxy']
    rows=[]
    for bp,f in data.groupby('bp'):
        base=f[f.share==1]
        cases={'Mix':f[f.share==.5],**dict(list(base.groupby('venue')))}
        for name,a in cases.items():
            ambiguous=a.small_end==True
            for scope,h in [('without_small_closes',a[~ambiguous]),
                            ('common_years',a[a.day>='2024-01-01'])]:
                result,_=metrics(h)
                rows.append(dict(name=name,bp=bp,scope=scope,removed=len(a)-len(h),
                                 removed_net=a.net.sum()-h.net.sum(),**result))
    save(pd.DataFrame(rows),'sensitivity')

if __name__=='__main__': main()

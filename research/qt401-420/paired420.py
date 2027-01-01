"""Fixed capital controls for identical starts and omitted orders."""
from maker420 import ROOT,net,pd,np,fill
from report150 import fixed


def summarize(a):
    rows=[]
    for (year,h),z in a.groupby([a.time.str[:4],a.h]):
        fees=[]
        for r in z.to_dict('records'):
            px=fill(r['side'],r['opening'],r['low'],r['high'])
            if px is not None:
                fees.append((r['r11'],net(r,px,11,11),net(r,px,2,11),net(r,px,4,22)))
        selected,price,maker,stress=np.array(fees).T
        rows.append(dict(year=year,h=h,n=len(z),fills=len(maker),taker=fixed(z.r11),
                         filled_only=fixed(selected),limit_same_fee=fixed(price),maker=fixed(maker),
                         stress=fixed(stress),without_best=fixed(sorted(maker)[:-1])))
    return pd.DataFrame(rows)


if __name__=='__main__':
    folder=ROOT/'btc141-150'
    for name,x in [('paired',pd.read_csv(folder/'matched.csv')),
                   ('breakdown',pd.concat([pd.read_csv(folder/f'h{h}.csv') for h in (35,120,240,720)]))]:
        summarize(x).to_csv(name+'.csv',index=False,float_format='%.12g')

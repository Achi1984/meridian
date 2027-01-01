"""Historical fixed event confirmation. Inputs via CLI. No network."""
from pathlib import Path
import pandas as pd,numpy as np,sys,json,zipfile,hashlib
out=Path(__file__).parent
manifest={}
def grab(p):
    p=Path(p)
    manifest[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def match(bar,side,target,stop):
    op,hi,lo=bar
    if (op-stop)*side<=0:return 'Stopp'
    if (op-target)*side>=0:return 'Ziel'
    st=lo<=stop if side>0 else hi>=stop
    tg=hi>=target if side>0 else lo<=target
    return 'both' if tg and st else 'Ziel' if tg else 'Stopp' if st else None
def spy(p):
    d=pd.read_csv(grab(p/'replay.csv'),parse_dates=['entrytime','exitminute'])
    b=pd.concat([pd.read_csv(grab(p/f'{n//12}_{n%12+1:02d}_SPY_1M.csv'),index_col=0,parse_dates=True) for n in range(2024*12+5,2025*12+10)]).sort_index().between_time('09:30','15:59').loc['2024-06-03':'2025-10-21']
    b=b[~b.index.strftime('%Y-%m-%d').isin('2024-07-03 2024-11-29 2024-12-24 2025-07-03'.split())|(b.index.hour<13)]
    assert b.index.is_unique and len(b)==135000 and b.index.year.max()<2027
    rows=[]
    for t in d[d.symbol.eq('TAQ')&d.reason.ne('Ende')].itertuples():
        s=1 if t.side=='Long' else -1
        z=t.reason=='Ziel'
        level=t.target if z else t.stop
        def touch(m):
            if m not in b.index or m.date()!=t.entrytime.date() or m<t.entrytime:return False
            return b.at[m,'high']>=level if z==(s==1) else b.at[m,'low']<=level
        hits=[touch(t.exitminute+pd.Timedelta(minutes=k)) for k in (-1,0,1)]
        first,when='none',None
        for m,op,h,l in b.loc[t.entrytime:t.exitminute,['open','high','low']].itertuples(name=None):
            code=match((op,h,l),s,t.target,t.stop)
            if code:first,when=code,m;break
        rows.append([t.entrytime,t.exitminute,t.reason,*hits,any(hits),first,when,first==t.reason and when==t.exitminute,first==t.reason])
    x=pd.DataFrame(rows,columns='entrytime exitminute reason minus1 exact plus1 within1 first first_minute same_first_exact same_first_by_exit'.split())
    x.to_csv(out/'SPY.csv',index=False)
    print(x.groupby('reason').agg({'entrytime':'size',**{k:'sum' for k in ['minus1','exact','plus1','within1','same_first_exact','same_first_by_exit']}}).to_string())
    print(pd.crosstab(x.reason,x['first']))
def tape(p,eco):
    with zipfile.ZipFile(eco) as f:
        raw=f.read('events40.json')
        manifest['events40.json']=hashlib.sha256(raw).hexdigest()
        events=json.loads(raw)
    for symbol,start,end in [('ALGO',21,26),('WLD',13,25)]:
        tabs=[]
        for day in range(start,end+1):
            t=pd.read_csv(grab(p/f'{symbol}-USDT-SWAP-trades-2026-12-{day}.zip'),usecols=['instrument_name','trade_id','created_time','price'])
            assert t.instrument_name.eq(symbol+'-USDT-SWAP').all() and (t.created_time<1798761600000).all()
            tabs.append(t)
        t=pd.concat(tabs).sort_values(['created_time','trade_id']).reset_index(drop=True)
        assert t.trade_id.is_unique
        rows=[]
        if symbol=='WLD':
            v=t.set_index('trade_id')
            for e in events['wld']:
                reason=e['reason']
                if reason=='time':continue
                num,price=e[reason+'_print']
                i=v.loc[num] if num in v.index else pd.Series(dict(price=np.nan,created_time=np.nan))
                rows.append([e['n'],reason,i.created_time==e[reason] and i.price==float(price),e[reason]-e['received'],e['exit_received']-e[reason]])
            r=pd.DataFrame(rows,columns='n reason verified print_minus_entry_receipt_ms exit_receipt_minus_print_ms'.split())
        else:
            for e in events['algo']:
                def prior(ts):
                    ix=t.created_time.searchsorted(ts)-1
                    if ix<0 or ix+1>=len(t):return pd.Series(dict(price=np.nan,created_time=np.nan))
                    return t.iloc[ix]
                close=e['at']+900000; a=prior(close);b=prior(e['result'])
                mark=float(e['mark'])
                rows.append([e['n'],e['leg'],a.price,a.price==mark if pd.notna(a.price) else None,close-a.created_time,e['result']-close,mark,b.price,round(10000*(b.price/mark-1),3)])
            r=pd.DataFrame(rows,columns='n leg tape_at_bar_close verified mark_age_ms receipt_lag_ms mark last_before_result delta_bp'.split())
        print(r.to_string(index=False))
        r.to_csv(out/(symbol+'.csv'),index=False)
if __name__=='__main__':
    assert match((5,7,3),1,6,4)=='both' and match((7,7,3),1,6,4)=='Ziel' and match((5,7,5),-1,4,6)=='Stopp'
    spy(Path(sys.argv[1]))
    tape(Path(sys.argv[2]),sys.argv[3])
    (out/'inputs.json').write_text(json.dumps(manifest,indent=2))

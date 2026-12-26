from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit('closed')
def read(path,**kw):
 guard();return pd.read_csv(path,float_precision='round_trip',**kw)
def events():
 e=read('../v44/events18.csv',usecols='id c day phase band block S S2 gone gap'.split()).rename(columns={'c':'coin','block':'b'})
 f=read('../m1823/context.csv',usecols=['id','lead'])
 e=e.merge(f,on='id',validate='1:1')
 e['yes']=(e.lead>0).astype(int)
 assert len(e)==15127 and e.day.max()<='2026-11-24' and e.groupby('day').yes.nunique().max()==1
 return e
if __name__=='__main__':
 e=events()
 guard();e[['id','phase','band','yes']].to_csv('flags',sep=' ',index=False,header=False)

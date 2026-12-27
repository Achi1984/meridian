"""Rebuild SEC event audit from local, pre-2027 Submissions JSON snapshots only."""
from pathlib import Path
import pandas as pd
import json

CIKS={'0000320193':'AAPL','0000789019':'MSFT','0001018724':'AMZN',
      '0001326801':'META','0001045810':'NVDA','0001288776':'GOOGL','0001652044':'GOOGL'}
EXCLUDE={'0000320193-19-000002':'guidance','0001045810-19-000004':'guidance',
         '0001045810-22-000133':'preliminary','0001652044-23-000034':'segment',
         '0001288776-15-000044':'duplicate_google'}

def extract(folder):
    events=[]
    for cik,ticker in CIKS.items():
        for f in sorted(Path(folder).glob('CIK'+cik+'*.json')):
            j=json.loads(f.read_text())
            x=pd.DataFrame(j.get('filings',{}).get('recent',j))
            if x.filingDate.max()>='2027-01-01':
                raise ValueError('scope')
            b=x[(x.form=='8-K') & x['items'].str.contains('2.02',regex=False) &
                x.filingDate.between('2015-01-01','2026-11-30')]
            for r in b.itertuples():
                events.append((ticker,cik,r.filingDate,r.acceptanceDateTime,r.accessionNumber,
                               EXCLUDE.get(r.accessionNumber,'include')))
    a=pd.DataFrame(events,columns='ticker cik filing accepted accession status'.split())
    assert a.accession.is_unique and len(a)==293 and (a.status=='include').sum()==288
    a.sort_values(['ticker','filing','accession']).to_csv('earn_events.csv',index=False)

if __name__=='__main__':
    extract('earncache')

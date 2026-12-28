"""Offline IN04–05. Run with Poppler and system timezone data."""
import os,subprocess,re,json
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from reservations import need
from assessment import read,base
def extract(cmd,p):
    return subprocess.check_output(cmd,cwd=p.parent,env=dict(os.environ,TZ='UTC',LC_ALL='C'),text=True)
def audit():
    events=[]
    for row in read('raw135/notes.json'):
        dt=datetime.strptime(row['competitiveAuctionCloseDate'][:10]+' '+row['competitiveAuctionCloseTime'],'%Y-%m-%d %I:%M %p')
        need(dt<datetime(2026,12,1),'cutoff')
        close=dt.replace(tzinfo=ZoneInfo('America/New_York')).astimezone(timezone.utc)
        p,=(base/'raw140').glob('R_'+dt.strftime('%Y%m%d')+'_*.pdf')
        body=extract(['pdftotext',*(['-layout'] if dt.month==10 else []),p.name,'-'],p)
        need(row['cusip'] in body and re.search(r'\bHigh(?: Yield)?[.\s1]*'+re.escape(row['highYield'])+r'(?!\d)',body),'result')
        meta=extract(['pdfinfo',p.name],p)
        created=datetime.strptime(re.search(r'CreationDate:\s*(.*)',meta)[1],'%a %b %d %H:%M:%S %Y UTC').replace(tzinfo=timezone.utc)
        events.append(dict(cusip=row['cusip'],high=row['highYield'],close_utc=close.isoformat(),
                           pdf_utc=created.isoformat(),updated_unknown_zone=row['updatedTimestamp'],first_public=None))
    need(len(events)==2 and '401 Authorization Required' in (base/'raw140/quotes-response.html').read_text(),'evidence')
    return dict(events=events,ief_anonymous=401,usable_quotes=0,test_allowed=False)
if __name__=='__main__':print(json.dumps(audit(),indent=2))

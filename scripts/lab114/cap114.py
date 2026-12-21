"""Public historical market cap tables, final Sunday at least one full day before each month."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json,re,time
from urllib.request import Request,urlopen
from data108 import DATES

def fetch(t):
    dt=datetime.fromtimestamp(t/1000,timezone.utc)-timedelta(days=2)
    d=(dt-timedelta(days=(dt.weekday()+1)%7)).strftime('%Y%m%d')
    url='https://coinmarketcap.com/historical/'+d+'/'
    with urlopen(Request(url,headers={'User-Agent':'Meridian-Research/1.0'}),timeout=25) as f:
        html=f.read(8000000).decode()
    print(d,len(html),html.count('marketCap'),html.count('dateAdded'))
    table=re.findall(r'<tr\b.*?</tr>',html,re.S)
    print(len(table),[re.sub('<[^>]+>',' ',x)[:135] for x in table[1:3]])
    for tag in ('marketCap','dateAdded','circulatingSupply','historicalData'):
        i=html.find(tag)
        if i>=0: print(html[i-65:i+110])
    return len(table)

if __name__=='__main__':
    Path('caps').mkdir(exist_ok=True)
    for t in (DATES[1],DATES[24]):
        fetch(t)
        time.sleep(1)

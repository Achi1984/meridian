"""Public day inventory for WT181–188. Never substitute price moves."""
import json
from datetime import date,timedelta
from xml.etree import ElementTree as ET
from tape210 import ThreadPoolExecutor,emit
from history import collect,stamp
from signals import cascade

def sample(d):
    _,events,url,sha,err=collect._sample(('SOL',stamp(d.year,d.month)))
    return [d.isoformat(),sha,err,sum(map(len,events.values())),sum(bool(cascade(v)) for v in events.values())]

def calendar():
    start=date(2022,1,1)
    return [start+timedelta(days=i) for i in range((date(2026,12,1)-start).days)]

def listing(kind):
    url='https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/'+kind+'/liquidationSnapshot/SOLUSDT/&max-keys=1000'
    try:
        tree=ET.fromstring(collect.download(url))
        return [url,tree.findtext('{*}IsTruncated'),[x.text for x in tree.findall('.//{*}Key')][:10]]
    except Exception as e:
        return [url,repr(e),None]

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        days=list(pool.map(sample,[d for d in calendar() if d.day==1]))
    emit('inventory.json',json.dumps([days,[listing(k) for k in ('daily','monthly')]]))

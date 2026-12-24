"""Public metadata only. Freeze the universe at the historical cut."""
import csv, urllib.request, json
from datetime import datetime,timezone

def fetch(url):
    with urllib.request.urlopen(url,timeout=25) as f:
        return json.load(f)

def utc(ms):
    return datetime.fromtimestamp(int(ms)/1000,timezone.utc).isoformat()

if __name__=='__main__':
    with open('meta.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['inst','kind','start','source'])
        for url in ['https://www.okx.com/api/v5/public/instruments?instType=SWAP',
                    'https://api.tardis.dev/v1/exchanges/okex-swap',
                    'https://api.tardis.dev/v1/instruments/okex-swap']:
            try:
                x=fetch(url)
                if 'instruments?' in url:
                    data=[(v['instId'],'listTime',utc(v['listTime'])) for v in x['data'] if v.get('listTime')]
                elif 'exchanges/' in url:
                    data=[(v['id'],'availableSince',v['availableSince']) for v in x['datasets']['symbols']]
                else:
                    print(list(x[0].keys()))
                    data=[(v['id'],'availableSince',v['availableSince']) for v in x]
                for coin,kind,start in data:
                    if coin.endswith('-USDT-SWAP') and start<'2026-12-01':
                        w.writerow([coin,kind,start,url])
                print(url,len(data))
            except Exception as e:
                print(url,str(e)[:100])

"""One-off public OKX historical probe, no account connection."""
import csv, json, time, urllib.request, urllib.parse
from datetime import datetime,timezone

def probe(c,d):
    stamp=int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()*1000)
    if not c.endswith('USDT') or not '2021-12-01'<=d<'2026-12-01':
        raise ValueError('scope')
    params=dict(instId=c[:-4]+'-USDT-SWAP',bar='1H',after=stamp,limit=2)
    url='https://eea.okx.com/api/v5/market/history-candles?'+urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url,timeout=8) as response:
            result=json.load(response)
        for bar in result.get('data') or []:
            if int(bar[0])==stamp-3600000 and bar[8]=='1' and float(bar[7])>0:
                return 'confirmed',bar[7]
        return 'no_match_'+str(result.get('code')),''
    except Exception as e:
        return str(e)[:70],''

if __name__=='__main__':
    with open('../seven/jobs.csv') as f,open('venue.csv','w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['coin','day','status','prior_quote'])
        for c,d,_ in csv.reader(f):
            status,quote=probe(c,d)
            w.writerow([c,d,status,quote])
            if '403' in status: break
            time.sleep(.25)

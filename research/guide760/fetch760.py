"""One-off public OKX market archives. No account or API keys."""
import csv,io,json,sys,time,urllib.request,urllib.parse,zipfile,hashlib
from datetime import datetime,timezone

def ts(y,m=1,d=1):
    return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp())

def raw(url):
    assert urllib.parse.urlparse(url).hostname in ('www.okx.com','static.okx.com')
    for retry in range(3):
        try:
            time.sleep(.28)
            req=urllib.request.Request(url,headers={'User-Agent':'Meridian-paper/1'})
            with urllib.request.urlopen(req,timeout=40) as response:
                return response.read(150_000_000)
        except Exception:
            if retry==2:
                raise
            time.sleep(2**retry)

def api(route,**args):
    p=json.loads(raw('https://www.okx.com/api/v5/'+route+'?'+urllib.parse.urlencode(args)))
    assert p['code']=='0',p.get('msg')
    return p['data']

def files(c,module,a,b):
    packet=api('public/market-data-history',instType='SWAP',module=module,instFamilyList=c+'-USDT',
               dateAggrType='monthly' if module==3 else 'daily',begin=a*1000,end=b*1000-1)
    return [r for p in packet for g in p['details'] for r in g['groupDetails']
            if r['filename'].startswith(c+'-USDT-SWAP')]

def funding(c,y):
    results={}
    for m,end in [(8 if y==2023 else 1,10),(10,13 if y==2023 else 12)]:
        for f in files(c,3,ts(y,m),ts(y,end) if end<13 else ts(y+1)):
            data=raw(f['url'])
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                rows=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode('utf-8-sig'))))
            results[f['filename']]=[hashlib.sha256(data).hexdigest(),rows]
    return results

def candles(c,y):
    a=ts(y,8) if y==2023 else ts(y)-2*86400
    b=ts(y+1) if y==2023 else ts(y,12)
    bars={}
    cursor=b*1000
    while cursor>a*1000:
        rows=api('market/history-candles',instId=c+'-USDT-SWAP',bar='30m',after=cursor,limit=300)
        assert rows
        for row in rows:
            t=int(row[0])//1000
            if t<a:
                continue
            assert t not in bars and row[8]=='1' and t*1000<cursor
            o,h,l,x=map(float,row[1:5])
            assert 0<l<=min(o,x)<=max(o,x)<=h
            bars[t]=[t,o,h,l,x]
        cursor=min(int(r[0]) for r in rows)
    assert sorted(bars)==list(range(a,b,1800))
    return list(sorted(bars.values()))

def book():
    a=ts(2026,10,15)
    out={}
    for module in (6,4):
        try:
            f=files('WLD',module,a,a+86400)
            out[str(module)]=f
            if f:
                break
        except Exception as e:
            out[str(module)]=str(e)
    for route,args in [('public/instruments',{'instType':'SWAP'}),('market/books',{'sz':50})]:
        out[route]=api(route,instId='WLD-USDT-SWAP',**args)
    return out

if __name__=='__main__':
    i=int(sys.argv[1])
    if i<5:
        r=candles('WLD' if i<4 else 'SOL',2023+min(i,3))
    elif i==5:
        r={}
        for c,y in [('WLD',y) for y in range(2023,2027)]+[('SOL',2026)]:
            try:
                r[c+str(y)]=funding(c,y)
            except Exception as e:
                r[c+str(y)]=str(e)
    else:
        r=book()
    print(json.dumps(r,separators=(',',':')))

import urllib.request as u,urllib.parse as p,json,time,zipfile,io,gzip,tarfile
def get(url):
    assert p.urlparse(url).hostname in ['static.okx.com','www.okx.com'] and url.startswith('https://')
    return u.urlopen(u.Request(url,headers={'User-Agent':'Meridian-paper/1'}),timeout=25)
print(json.load(get('https://www.okx.com/api/v5/market/books?instId=BTC-USDT-SWAP&sz=5')))
for m in (4,1,6):
    try:
        time.sleep(1)
        url=f'https://www.okx.com/api/v5/public/market-data-history?module={m}&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=daily&begin=1794355200000&end=1794355200000'
        payload=json.load(get(url))
        print(m,str(payload)[:700])
        info=payload['data'][0]['details'][0]['groupDetails'][0]
        with get(info['url']) as f:
            raw=f.read(4096)
            print(raw[:60])
            if raw[:2]==b'PK' and float(info['sizeMB'])<60:
                z=zipfile.ZipFile(io.BytesIO(raw+f.read(64_000_000)))
                print(z.namelist()[:2],z.open(z.namelist()[0]).read(400))
            elif raw[:2]==b'\x1f\x8b':
                import zlib
                print(zlib.decompressobj(31).decompress(raw,1300)[:1200])
    except Exception as e: print(type(e).__name__,str(e)[:150])

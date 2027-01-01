"""Public historical L2 sample. Keep no expiring download links."""
from fetch760 import files,ts,urllib,json
import gzip,io,csv

def stream():
    a=ts(2026,10,15)
    f=files('WLD',6,a,a+86400)[0]
    u=urllib.parse.urlparse(f['url'])
    assert u.hostname in ('qp-pri-hk.oss-cn-hongkong.aliyuncs.com','static.okx.com')
    req=urllib.request.Request(u._replace(scheme='https').geturl(),headers={'User-Agent':'Meridian-paper/1'})
    with urllib.request.urlopen(req,timeout=90) as response:
        with gzip.GzipFile(fileobj=response) as gz:
            yield from io.TextIOWrapper(gz,encoding='utf-8-sig')

if __name__=='__main__':
    it=stream()
    print(json.dumps([next(it)[:4000] for i in range(5)]))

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

def snapshots():
    targets=[t*1000+d for t in (1792031400,1792078200) for d in (0,250,1000)]
    it=stream()
    assert next(it).startswith('"timeMs","exchTimeMs"')
    out={}
    for line in it:
        received,exchange,_=line.split(',',2)
        if int(exchange)<targets[0] or int(received)<targets[0]:
            continue
        r=line.strip().split(',')
        while targets and min(int(exchange),int(received))>=targets[0]:
            stamp=targets.pop(0)
            assert max(int(exchange),int(received))-stamp<=5000
            out[stamp]=r
        if not targets:
            break
    assert not targets
    return out

if __name__=='__main__':
    print(json.dumps(snapshots()))

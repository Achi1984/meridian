"""Public diagnostic snapshots only. No orders."""
import json,sys,subprocess,time,math,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m19'))
from ledger import guard,save
def get(endpoint):
    guard()
    body=json.loads(subprocess.check_output(['curl','-fsSL','--max-time','15','https://www.okx.com/api/v5/'+endpoint]))
    guard()
    return body['data'][0]
def price(levels,qty):
    cost=0.
    left=qty
    for px,size,*_ in levels:
        q=min(left,float(size))
        cost+=q*float(px)
        left-=q
        if left<=0:return cost/qty
    raise ValueError('depth')
def capture(folder):
    guard()
    folder.mkdir(exist_ok=True,parents=True)
    spec=get('public/instruments?instType=SWAP&instId=ALGO-USDT-SWAP')
    assert spec['ctValCcy']=='ALGO'
    (folder/'spec.json').write_text(json.dumps(spec))
    for k in range(24):
        try:
            d=get('market/books?instId=ALGO-USDT-SWAP&sz=20')
            t=int(d['ts'])
            guard(t)
            if abs(time.time()*1000-t)<60000:
                (folder/f'{t}.json').write_text(json.dumps(d))
        except (subprocess.CalledProcessError,KeyError,IndexError):pass
        time.sleep(6)
def report(folder,out):
    guard()
    spec=json.loads((folder/'spec.json').read_text())
    unit=float(spec['ctVal'])
    lot=float(spec['lotSz'])
    rows=[]
    for f in sorted(folder.glob('1*.json')):
        d=json.loads(f.read_text())
        guard(int(d['ts']))
        a,b=float(d['asks'][0][0]),float(d['bids'][0][0])
        if not a>b>0: raise ValueError('book')
        mid=(a+b)/2
        n=math.floor(1000/(mid*unit*lot))*lot
        x=price(d['asks'],n)
        y=price(d['bids'],n)
        rows.append(dict(ts=d['ts'],bid=b,ask=a,contracts=n,ctVal=unit,notional=n*unit*mid,
            spread_bp=(a-b)*1e4/mid,depth_roundtrip_bp=(x-y)*1e4/mid))
    save(out,rows)
    print(len(rows),[(k,statistics.median(r[k] for r in rows),max(r[k] for r in rows)) for k in ('spread_bp','depth_roundtrip_bp')])
if __name__=='__main__':
    if len(sys.argv)==2:capture(Path(sys.argv[1]))
    else:report(*map(Path,sys.argv[1:]))

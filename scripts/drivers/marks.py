"""One-minute mark at each settlement, for funding on the marked notional."""
from collect import *


def mark(item):
    sym,t=item
    d=datetime.fromtimestamp(t,timezone.utc).date().isoformat()
    raw=zipped(f'futures/um/daily/markPriceKlines/{sym}/1m/{sym}-1m-{d}.zip')
    for r in csv.reader(io.StringIO(raw)):
        if r and r[0].isdigit() and int(r[0])//1000==t:
            return sym,t,float(r[1])
    return sym,t,None


if __name__=='__main__':
    data=json.loads(Path(__file__).with_name('perps.json').read_text())
    items=[(s,k) for s,v in data.items() for t,a,b,r in v.values()
           for k,_,rate in r if t<k<=t+3600]
    out={s:{} for s in data}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for s,t,p in pool.map(mark,items):
            out[s][t]=p
    Path('marks.json').write_text(json.dumps(out))

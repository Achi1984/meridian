"""Combine the public archive snapshots and reconstruct only required open prices."""
from study310 import *

def main():
    records=[]
    for y in YEARS:
        with open('part'+str(y)) as src:
            records.extend(map(json.loads,src))
    assert not any(r[0]=='missing' for r in records)
    Path('archives.json').write_text(json.dumps(records,separators=(',',':'))+'\n')
    groups=defaultdict(set)
    rows=[r for r in inputs() if r['name']!='Trend']
    alerts=events()
    for source in ('BTC','Coin','proxy'):
        for r,t in affected(rows,alerts,source):
            groups[r['year'],r['coin']].update((r['start'],t))
    with open('prices.csv','w',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['coin','t','open','fund'])
        pins=json.loads((ROOT/'guide260/pins.json').read_text())
        for y in YEARS:
            raw=json.loads((ROOT/f'guide260/part{y}').read_text())
            for coin in ('ALGO','WLD'):
                bars,rates,hashes=raw[coin]
                assert all(pins[k]==v for k,v in hashes.items())
                carry=0.
                todo=groups[y,coin]
                for t,o,*rest in bars:
                    carry+=o*rates.get(str(t),0.)
                    if t in todo:
                        writer.writerow([coin,t,o,carry])
                        todo.remove(t)
                assert not todo


if __name__=='__main__':
    main()

"""Secondary exit only at next open following a known inside close."""
from pathlib import Path
import math, json, csv, sys
from confirm import data


def prepare(files):
    keys=set()
    with open('exits.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('symbol','start','ts','price','carry'))
        for p in files:
            for line in Path(p).read_text().splitlines():
                s,y,values=json.loads(line)
                assert (s,y) not in keys
                keys.add((s,y))
                for row in values:
                    w.writerow([s,*row])
    assert len(keys)==60


def early(t,x,bp):
    a=t['entry']
    e=float(x['price'])
    assert int(x['ts'])==t['start']+14400*t['back']<=t['end']
    assert math.isfinite(e) and e>0 and t['back']>0
    return (t['side']*(e-a)+float(x['carry'])-bp*.0001*(a+e))/(abs(a-t['stop'])+.0016*a)


def paired():
    with Path(__file__).with_name('exits.csv').open() as f:
        records=list(csv.DictReader(f))
    lookup={(r['symbol'],int(r['start'])):r for r in records}
    assert len(lookup)==len(records)
    rows=data()
    for t in rows:
        x=lookup.pop((t['symbol'],t['start']),None)
        assert bool(x)==(0<t['back']<=(t['end']-t['start'])//14400)
        t['changed']=bool(x)
        t['new']=early(t,x,8) if x else t['base']
        t['new2']=early(t,x,16) if x else t['stress']
    assert not lookup
    return rows


if __name__=='__main__':
    if len(sys.argv)>1:
        prepare(sys.argv[1:])
    a=paired()
    for k,b in [('all',a),('fast',[t for t in a if t['fast']]),('down',[t for t in a if t['state']==-1]),
                ('other',[t for t in a if not t['fast']])]+[(y,[t for t in a if t['year']==y]) for y in range(2024,2027)]:
        print(k,len(b),sum(t['changed'] for t in b),*[round(sum(t[c] for t in b),3) for c in ('base','new','new2')],
              round(sum(sorted(t['new'] for t in b)[:-10]),3))

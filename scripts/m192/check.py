"""Cross-check #2609 cash flows and #2612 exits against the generated journal."""
from study import *
def verify(folder,output,fees,exits):
    guard()
    books={s:market(folder/(s+'.json')) for s in SYMS}
    grouped=defaultdict(list)
    with (output/'journal.csv').open() as f:
        for x in csv.DictReader(f):
            grouped[x['run']].append(x)
    n=matches=0
    with (output/'outcomes.csv').open() as f:
        for res in csv.DictReader(f):
            s=res['symbol']
            cap=float(res['cap'])
            if abs(cap-333.333333)<1e-5: cap=1000./3
            key=f"{s}_{res['variant']}_{res['bps']}_{cap}_{res['trail']}"
            rows=grouped.pop(key)
            cash=1000.
            for x in rows:
                m=books[x['symbol']]
                i,j=int(x['i']),int(x['j'])
                a,z=m.b[i],m.b[j]
                events=[(y['time'],y['open'],m.r[y['time']]) for y in m.b[i:j+1] if y['time'] in m.r]
                ref=fees(1,float(x['qty']),a['time'],z['time'],a['open'],z['open'],events,int(res['bps']))
                if any(abs(u-float(x[k]))>1e-8 for u,k in zip(ref,['gross','fees','funding','net'],strict=True)):
                    raise ValueError('fees')
                cash+=ref[-1]
                n+=1
            if abs(cash-1000-float(res['net']))>1e-6: raise ValueError('account')
            if res['variant'] in ('base','dynamic'):
                m=books[s]
                ref=exits(m.b,list(signals(m.b,m.v)),bool(int(res['trail'])))
                if list(ref)!=[(int(x['i']),int(x['j'])) for x in rows]: raise ValueError('exits')
                matches+=len(rows)
    if grouped: raise ValueError('unmatched runs')
    print(n,'cash flows,',matches,'entry/exit pairs')
if __name__=='__main__':
    guard()
    from scripts.m19_reference.reference import settle as ref_fees
    from scripts.m192_reference.reference import exits
    verify(Path(sys.argv[1]),Path(sys.argv[2]),ref_fees,exits)

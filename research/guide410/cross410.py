"""Optional check using separately retrieved agent reference files."""
from math import isclose
import study410 as m
import delta_ref, passive_ref

rows=m.load()
quotes={(r['coin'],int(r['start'])):tuple(float(r[x]) for x in ('prior','o','h','l','v'))
        for r in m.s.read('quotes.csv')}
a=b=0
miss=[]
for r in rows:
    if r['cut']:
        for bp in (11,22):
            expected=delta_ref.delta('long' if r['side']==1 else 'short',r['entry'],r['exit'],
                                     r['early'],(r['funding'],r['carry']),0,r['size'],bp)
            diff=m.pnl(r,'beide',r['size'],stress=bp/11)-m.pnl(r,'Basis',r['size'],stress=bp/11)
            assert isclose(diff,expected,abs_tol=1e-9)
            a+=1
    k=r['coin'],r['start']
    if k in quotes:
        *prices,v=quotes.pop(k)
        actual=m.fill(r['side'],*prices)
        assert v>0 and actual==passive_ref.fill(r['side'],*prices)
        b+=1
        if actual is None and r['coin']=='WLD':
            miss.append(m.pnl(r,'Long',r['size']))
assert not quotes and (a,b)==(1508,3206)
print(a,b,len(miss),sum(miss))

from algo_abgleich import abgleich,Eintrag
from decimal import Decimal
from test_horizon import scenario,analyze,M,T
for i in range(-50,51):
    s,d,p=scenario()
    d[T+420*M]['bars']['opens'][0]=1+i/1000
    p['bid']=1-i/2000
    p['fees']=900*(1+p['bid'])*.0007
    p['net']=900*(p['bid']-1)-p['fees']+p['funding']
    a=analyze(s,d,s['last'])
    refs=[Eintrag(n,T,Decimal(str(r['rows'][0]['reference_net']))) for n,r in a.items()]
    out=abgleich(refs,[Eintrag('Adaptive',T,Decimal(str(p['net'])))])
    assert len(out.paare)==1 and len(out.offen)==2 and not out.fehlend
    assert abs(float(out.netto_differenz_usdt)-a['Adaptive']['delta_usdt'])<1e-7
    assert abs(a['Adaptive']['exit_totals']['horizon_usdt']-i*.9)<1e-7
print('101 OK')

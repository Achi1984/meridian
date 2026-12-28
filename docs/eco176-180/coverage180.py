"""Only closed journal accounting. Unknown costs and margin stay unknown."""
from audit180 import D, read, check,json
def coverage():
    a=read('capital175.json')
    v=read('verify180/result.json')
    out={}
    for h in ('120','240','120+240'):
        p=a['paper'][h]
        if '+' not in h:
            s=read('raw180/v12-algo-'+h+'.json')
            check(s['live'] is False and s['position'] is None and s['observed_until']==1798470000000)
            check(s['closed']==p['count'] and abs(s['net']-D(p['net']))<D('1e-8'))
            check(s['initial']==1000 and abs(s['cash']-s['initial']-s['net'])<D('1e-8'))
        else:
            for k,g in [('paper','paper'),('l2_subset','L2')]:
                x,y=a[k][h],v[g]
                check(D(x['peak'])==D(y['peak']) and D(x['overlap_hours'])*3600000==y['shared_ms'])
        cost=D(p['fees'])+D(p['funding'])
        net=D(p['net'])
        out[h]=dict(gross=net+cost,model_cost=cost,net_before_overhead=net,
                    full_coverage=p['min_initial'],shortfall=D(p['min_initial'])-1000*len(h.split('+')),
                    actual_margin=None,liquidity_reserve=None,full_cost_net=None)
    return out
if __name__=='__main__':print(json.dumps(coverage(),default=str,indent=2))

from replay60 import ROOT,D,FEE,json,read,check

def load(file,pin):
    return json.loads(read(ROOT/file,pin))
def review(rows,clocks,other):
    check(len(rows)==len(clocks)==len(other)==4)
    for i,(r,c,v) in enumerate(zip(rows,clocks,other),1):
        check(i==r['n']==c['n']==v['n'] and c['signal'])
        check(r['reference']==c['T'] and r['start']==c['start'])
        check(r['pre_ts']<c['T']<r['entry_ts']<r['exit_ts'])
        check(D(r['planned'])<=D(r['cap'])<=1000 and D(r['entry_impact'])>=0)
        stress=D(r['buy'])*(1+2*FEE)+D(r['entry_impact'])
        check(D(v['stress_debit'])==stress)
        for k in ('n','lots','pre_ts','entry_ts','exit_ts','over'):
            check(v[k]==r[k])
        for k in ('buy','sell','fees','funding','net','stress'):
            check(D(v[k])==D(r[k]))
        check(r['over']==(D(r['debit'])>D(r['cap'])))
        r.update(stress_debit=stress,stress_over=stress>D(r['cap']))
    accepted=[r for r in rows if not r['over']]
    return dict(state='LOCKED',rows=rows,within_budget=len(accepted),
                within_stress=sum(not r['stress_over'] for r in rows),
                subset_net=sum(D(r['net']) for r in accepted),actual=None,release=False)

def run():
    return review(load('replay60.json','3cfc2ad3aa98520945b5e7068f312bd70c1eb2b08524a2ebbeebcdd556fa87d1'),
                  load('clock56.json','c716d7512e22f3714f17a7ee56e6fb41b3e36ec0d69842c50b340d4aa1e9a356'),
                  load('counter59.json','1ba09999b760dd27e8748a221cb6bf57022cfaeeb2b8f3419dc88184a48e4bcb'))
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))

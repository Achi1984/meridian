from audit import read,eq,require,json,D
def extra():
    a=read('raw135/last240.json')
    require(a['live'] is False and a['observed_until']<1798758000000 and a['closed']==4 and a['position']['at']==1798449300000,'recheck exit')
    w=read('raw135/wld.json')
    require(not w['orders_placed'],'orders')
    b=w['accounts']['baseline']
    eq(sum(x['net'] for x in b['ledger']),b['net'])
    eq(b['net']+b['unrealized_net'],b['total_net'])
    d=read('raw135/cubrik.json')
    require(d['demo'] and all(x['demo'] for x in d['trades']),'scope')
    eq(sum(x['realizedPnl'] for x in d['trades']),d['balance']-100000)
    residual=d['equity']-d['balance']-sum(x['unrealizedPnl'] for x in d['positions'])
    f=read('raw135/cubrik_follow.json')
    require(f['demo'] and f['balance']==d['balance'],'demo change')
    second=f['equity']-f['balance']-sum(x['unrealizedPnl'] for x in f['positions'])
    return dict(last240=a['observed_until'],due=a['position']['at']+14400000,exit=None,wld_closed=b['net'],
                wld_marked=b['total_net'],cubrik_residual=residual,follow_residual=second,cubrik_accepted=max(abs(second),abs(residual))<=D('0.01'),capital_release=False)
if __name__=='__main__':print(json.dumps(extra(),default=str,indent=2))

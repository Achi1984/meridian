from audit import read,check,eq,D,json
s=read('raw165/demo.json')
check(s['demo'] and not s['error'] and s['currency']=='USD','scope')
p=s['positions']
check(len(p)==9 and all(x['openedAt']<'2027' and x['side'] in ('short','long') for x in p),'positions')
net=sum(x['unrealizedPnl'] for x in p)
eq(s['balance']+net,s['equity'])
n={x['symbol']:x['quantity']*x['entryPrice'] for x in p}
check(len(n)==len(p),'duplicates')
a=read('result165.json')
b=read('verify165/result.json')
check(len(a['records'])==len(b['trades'])==5,'coverage')
for x,y in zip(a['records'],b['trades']):
    for field in ('entry_lag_ms','exit_lag_ms','n','paper'):eq(x[field],y[field])
    if x['l2'] is None:check(y['eligible_net'] is None,'unpaired')
    else:eq(x['l2'],y['eligible_net'])
eq(a['paired_l2'],b['paired_net'])
eq(a['paper'],b['all_paper'])
out=dict(unrealized=net,without_stop=[x['symbol'] for x in p if x['stopLoss'] is None],
         gross_at_par=sum(n.values()),xrp_pct=n['XRP/USDT']*100/sum(n.values()),xrp_pnl=next(x['unrealizedPnl'] for x in p if x['symbol']=='XRP/USDT'),
         all_paper=a['paper'],paper_without_best=D(a['paper'])-max(D(x['paper']) for x in a['records']),
         paired_gap=D(a['paired_l2'])-D(a['paired_paper']),net_verified=False,release=False)
print(json.dumps(out,default=str,indent=2))

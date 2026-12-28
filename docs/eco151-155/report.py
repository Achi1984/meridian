"""ECO151–155. Read-only December operational reconstruction."""
import sys,json,csv,hashlib
from pathlib import Path
from decimal import Decimal as D
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('end150','eco146-150','end140','eco136-140')]
from audit import details,equal,read,verify,need,local
from recheck import derive
def report():
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    new=read('raw155/algo.json')
    status=verify(read('raw150/algo.json'),new,read('raw155/delta.json'))
    need(new==read('raw155/accounts/v12-algo-240.json'),'snapshot')
    rs=details()
    positions,_=derive()
    starts={'ICP':1797979500000,'ENA':1797979500000,'ETC':1797978600000}
    focus=[r for r in rs if starts.get(r['coin'])==r['entry']]
    check=read('verify155/result.json')
    need(len(focus)==len(check['trades'])==13,'coverage')
    for r in focus:
        x,=[x for x in check['trades'] if x['acct']==r['account'] and x['coin']==r['coin']]
        need((r['entry'],r['end'])==(x['start'],x['end']),'pair')
        for k in ('gross','net','funding','fees'):equal(r[k],x['fee' if k=='fees' else k])
    a=max(r['entry'] for r in focus)
    b=min(r['end'] for r in focus)
    need(a<b,'no overlap')
    total=sum(n for (_,c,t),(end,n) in positions.items() if t<=a and (end is None or end>a))
    principal=sum(positions[r['account'],r['coin'],r['entry']][1] for r in focus)
    equal(principal,check['totals']['principal'])
    windows=[]
    for i,(l,h) in enumerate([(1797975000000,1797978600000),(a,1797993900000),(a,b),(1797978600000,a)]):
        moves={}
        for c in ('BTC','ETH',*starts):
            prices={int(r[0]):D(r[1]) for r in read('raw155/'+c+'.json')['data']}
            moves[c]=(prices[h]/prices[l]-1)*100
            if i<2:equal(moves[c],check['moves'][i]['pct'][c])
        windows.append(dict(start=local(l),end=local(h),pct=moves))
    e,=read('raw155/52287564082-1.json')
    p=read('raw135/acct/v12-algo-120.json')['position']
    need(e['action']=='exit' and e['exit_time']==p['at']+7200000 and all(e[k]==p[k] for k in ('entry','at','qty','entry_fee')),'120')
    equal(e['gross'],(e['price']-p['entry'])*p['qty'])
    equal(e['exit_fee'],e['price']*p['qty']*D('.0007'))
    equal(e['entry_fee'],p['entry']*p['qty']*D('.0007'))
    equal(e['net'],e['gross']-e['entry_fee']-e['exit_fee']-e['funding'])
    rs.append(dict(account='v12-algo-120',net=e['net'],fees=e['entry_fee']+e['exit_fee'],funding=e['funding']))
    ranks=[]
    for f in sorted(root.glob('raw155/accounts/v12-*.json')):
        s=read(f)
        trades=[r for r in rs if r['account']==f.stem]
        need(not s['live'] and len(trades)==s['closed'] and s['observed_until']<1798758000000,'scope')
        net=sum(t['net'] for t in trades)
        equal(net,s.get('realized',s['net']))
        ranks.append(dict(account=f.stem,asof=local(s['observed_until']),initial=s['initial'],closed=len(trades),net=net,
                        fees=sum(t['fees'] for t in trades),funding=sum(t['funding'] for t in trades),
                        realized_pct=100*D(net)/s['initial'],marked=s['equity']-s['initial']))
    need(len(ranks)==21 and sum(r['closed'] for r in ranks)==len(rs)==75,'coverage')
    ranks.sort(key=lambda r:(not r['closed'],-r['realized_pct'],r['account']))
    return dict(algo240=status,algo120_exit=e['net'],moves=windows,overlap_principal=principal,
                concurrent=total,share_pct=principal*100/total,loss_group=check['totals'],
                net=sum(t['net'] for t in rs),ranking=ranks,release=False)
if __name__=='__main__':
    data=report()
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=data['ranking'][0].keys())
        w.writeheader()
        w.writerows(data['ranking'])
    else:print(json.dumps(data,indent=2,default=str))

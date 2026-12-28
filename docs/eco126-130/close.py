"""One offline receipt check. No polling, network, orders or runtime access."""
from audit import read,need,equal,fee,D,json,root
import sys
def verify_close(rows):
    a=read('raw130/v12-algo-240.json')
    p=a['position']
    found=[x for x in rows if x.get('action')=='exit' and x['at']==p['at']]
    if not found:return dict(state='pending',net=None)
    need(len(found)==1,'duplicate')
    r=found[0]
    need(r['exit_time']==p['at']+14400000 and r['exit_time']<1798758000000,'model clock')
    for k in ('entry','entry_fee','qty'):equal(r[k],p[k])
    need(r['price']>0,'price')
    equal(r['qty']*r['price']*fee,r['exit_fee'])
    equal(r['entry']*r['qty']*fee,r['entry_fee'])
    gross=r['qty']*(r['price']-r['entry'])
    equal(r['gross'],gross)
    net=gross-r['entry_fee']-r['exit_fee']-r['funding']
    equal(net,r['net'])
    return dict(state='paper_only',net=net,execution_verified=False)
if __name__=='__main__':print(json.dumps(verify_close(read(sys.argv[1])),default=str))

"""Log timestamps for all closed standalone ALGO model positions."""
from audit import read,root,ms,eq,check,D,statistics,json,csv,sys
def run():
    clocks={}
    for group in ('entries','otherlogs','logs'):
        for z in read('raw165/'+group+'.json'):
            iso,tag,s=z['line'].split(' ',2)
            x=json.loads(s,parse_float=D)
            h={'ALGO_PAPER':60,'ALGO_120_PAPER':120,'ALGO_240_PAPER':240,'ALGO_480_forward':480}[tag]
            check(x['live'] is False and x['market']=='ALGO-USDT-SWAP' and ms(iso)<1798758000000,'scope')
            if x.get('position'):
                p=x['position']
                clocks[h,'in',p['at']]=(ms(iso),z['job'],p['entry'])
            if group=='otherlogs' or (group=='logs' and not x.get('position')):
                clocks[h,'out',x['closed']]=(ms(iso),z['job'],x['net'])
    result=[]
    for h,num in [(60,7),(120,6),(240,5),(480,3)]:
        path='v12-algo-'+('paper' if h==60 else str(h))
        files=list(root.glob('raw80/'+path+'/*.json'))+list(root.glob('raw130/'+path+'/*.json'))
        if h==120:files.append(root/'raw155/52287564082-1.json')
        if h==240:files.append(root/'raw160/delta.json')
        rows=sorted((r for f in files for r in read(f) if r['action']=='exit'),key=lambda r:r['at'])
        check(len(rows)==num,'coverage')
        net=D(0)
        for n,r in enumerate(rows,1):
            t=r['at']
            u=r['exit_time']
            a,job1,entry=clocks[h,'in',t]
            b,job2,total=clocks[h,'out',n]
            check(u-t==h*60000 and t<a<u<b,'chronology')
            eq(entry,r['entry'])
            net+=r['net']
            eq(total,net)
            result.append(dict(minutes=h,n=n,entry_ms=t,entry_job=job1,entry_log=a,entry_lag_ms=a-t,
                        exit_ms=u,exit_job=job2,exit_log=b,exit_lag_ms=b-u,net=r['net']))
    return result
if __name__=='__main__':
    rows=run()
    w=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

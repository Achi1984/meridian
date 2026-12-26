"""Private scheduled execution only. No broker account and no API keys."""
import asyncio, json, os, time
from urllib.parse import urlsplit
from urllib.request import build_opener,HTTPRedirectHandler,Request
from datetime import datetime
from neon_functions import parse_trigger_delivery, ScheduleTriggerInvocation,TriggerDeliveryError
from paper import guard,clock,LOCK,Q,M,tick
from runner import unpack,pack
from feeds import snapshot

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def sql(statement,*params):
    guard(clock()+25000)
    dsn=os.environ['DATABASE_URL']
    host=urlsplit(dsn).hostname
    if not host or not host.endswith('.neon.tech'):raise ValueError('host')
    req=Request('https://'+host+'/sql',data=json.dumps(dict(query=statement,params=params)).encode(),
                headers={'Content-Type':'application/json','Neon-Connection-String':dsn})
    with build_opener(NoRedirect).open(req,timeout=18) as res:return json.load(res)['rows']

def observe():
    guard(clock()+60000)
    row,=sql('select active,ledger,version from public.algo_paper where id=1')
    active=row['active'] in (True,'t','true')
    st=unpack(row['ledger'])
    if st['paused']:return
    s=snapshot(strict=not active)
    if active and st['last']>=s['t']:return
    if active and s['signal'] and s['t']<=s['now']<s['t']+5*M:
        time.sleep(max(0,(s['t']+5*M+1500-clock())/1000))
        guard(clock()+60000)
        s=snapshot(strict=False)
    nextstate=tick(st,s) if active else st
    probe=dict(now=s['now'],boundary=s['t'],errors=s['errors'],oi=max(s['oi'],default=None),
        quote_age=s['now']-s['quote_ms'],spread=s['spread_bps'],mode='active' if active else 'probe')
    saved=sql('update public.algo_paper set checked_at=now(),ledger=$1,probe=$2::jsonb,version=version+1 where id=1 and version=$3 and active=$4 returning version',
          pack(nextstate),json.dumps(probe),str(row['version']),'true' if active else 'false')
    if not saved:raise ValueError('concurrent writer')
    print('ALGO',json.dumps(probe))

async def app(scope,receive,send):
    if scope['type']=='lifespan':
        while True:
            event=await receive()
            if event['type']=='lifespan.startup':await send({'type':'lifespan.startup.complete'})
            elif event['type']=='lifespan.shutdown':
                await send({'type':'lifespan.shutdown.complete'})
                return
    if scope['type']!='http':return
    async def finish(code):
        await send({'type':'http.response.start','status':code,'headers':[]})
        await send({'type':'http.response.body','body':b''})
    if clock()>=LOCK-60000:return await finish(410)
    if scope['method']!='POST' or scope['path']!='/observe':return await finish(404)
    body=b''
    while True:
        event=await receive()
        if event['type']!='http.request':return
        body+=event['body']
        if len(body)>8192:return await finish(413)
        if not event.get('more_body'):break
    try:
        job=parse_trigger_delivery(scope['headers'],body)
        if not isinstance(job,ScheduleTriggerInvocation) or job.trigger.name!='algo-quarter':return await finish(403)
        ms=int(datetime.fromisoformat(job.data.scheduled_at.replace('Z','+00:00')).timestamp()*1000)
        if not 0<=clock()-ms<5*M:return await finish(409)
        await asyncio.to_thread(observe)
    except TriggerDeliveryError as e:return await finish(e.status_code)
    except Exception as e:
        print('ALGO error',type(e).__name__,getattr(e,'code',0))
        return await finish(503)
    return await finish(204)

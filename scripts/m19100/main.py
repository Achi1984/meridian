"""Private scheduled execution only. No broker account and no API keys."""
import asyncio, json, os, time
from urllib.parse import urlsplit
from urllib.request import build_opener,HTTPRedirectHandler,Request
from datetime import datetime
from neon_functions import parse_trigger_delivery, ScheduleTriggerInvocation,TriggerDeliveryError
from execution import collect, compare
from horizon import analyze
from quality import enrich
from audit import report,START
from capture import guard,clock,LOCK,Q,M,capture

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

def observe(ms):
    t=ms-7*M
    guard(clock()+60000)
    row,=sql('select active,ledger,version from public.algo_paper where id=1')
    try:
        status,sample=capture(row,t,clock())
    except (ValueError,TypeError,KeyError,IndexError):
        guard(clock()+30000)
        status,sample='invalid_snapshot',{}
    # Keep raw observations even if accounting fails. Never log the ledger.
    try:
        prior=sql("""SELECT slot,status,sample-'analysis'-'accounts'-'comparison' AS sample
                     FROM public.algo_observations WHERE slot<$1::bigint ORDER BY slot""",str(t))
        for r in prior:
            if isinstance(r['sample'],str):r['sample']=json.loads(r['sample'])
        state=json.loads(row['ledger'].split('```json\n')[1].split('\n```')[0])
        sample['analysis']=report(state,prior+[dict(slot=t,status=status,sample=sample)],clock())
    except Exception as exc:
        sample['analysis_error']=type(exc).__name__
        print('ALGO analysis rejected',type(exc).__name__)
    try:
        sample['reference']=collect(t)
        if 'analysis' in sample:
            series={int(r['slot']):r['sample'].get('reference',{}) for r in prior}
            series[t]=sample['reference']
            now=clock()
            try:
                sample['comparison']=analyze(state,series,now)
                sample['comparison_version']='M19.101'
            except Exception as exc:
                sample['horizon_error']=type(exc).__name__
                sample['comparison']=compare(state,series,now)
            if 'horizon_error' not in sample:
                try:
                    enrich(sample['comparison'],state,[r['sample'] for r in prior]+[sample],now)
                    sample['quality_version']='M19.103'
                except Exception as exc:
                    sample['quality_error']=type(exc).__name__
    except Exception as exc:
        sample['comparison_error']=type(exc).__name__
    saved=sql("""INSERT INTO public.algo_observations(slot,source_version,status,sample)
                 SELECT $1::bigint,$2::bigint,$3,$4::jsonb
                 WHERE now()<timestamptz '2026-12-31 23:00:00+00'
                 ON CONFLICT(slot) DO NOTHING RETURNING slot""",
              str(t),str(row['version']),status,json.dumps(sample,allow_nan=False))
    print('ALGO observer',t,status,len(saved))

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
    if scope['method']!='POST' or scope['path']!='/capture':return await finish(404)
    body=b''
    while True:
        event=await receive()
        if event['type']!='http.request':return
        body+=event['body']
        if len(body)>8192:return await finish(413)
        if not event.get('more_body'):break
    try:
        job=parse_trigger_delivery(scope['headers'],body)
        if not isinstance(job,ScheduleTriggerInvocation) or job.trigger.name!='algo-observer':return await finish(403)
        ms=int(datetime.fromisoformat(job.data.scheduled_at.replace('Z','+00:00')).timestamp()*1000)
        if ms%Q!=7*M or not 0<=clock()-ms<5*M:return await finish(409)
        await asyncio.to_thread(observe,ms)
    except TriggerDeliveryError as e:return await finish(e.status_code)
    except Exception as e:
        print('ALGO error',type(e).__name__,getattr(e,'code',0))
        return await finish(503)
    return await finish(204)


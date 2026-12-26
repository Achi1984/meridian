"""Public ALGO simulation summary. No request parameters reach SQL or output."""
import asyncio, json, os, time, math
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener,HTTPRedirectHandler,Request

LOCK=1798758000000
NAMES=('Control','OI','Adaptive')
def clock():return time.time_ns()//1000000

def number(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError()
    return x

def summary(row):
    st=json.loads(row['ledger'].split('```json\n')[1].split('\n```')[0])
    if st['schema']!='ALGO-199.1' or not 0<number(st['last'])<LOCK:raise ValueError()
    accounts=[st['accounts'][name] for name in NAMES]
    trades=[{number(t['signal']):number(t['net']) for t in a['trades']} for a in accounts]
    common=set.intersection(*(set(m) for m in trades))
    rows=[]
    for a,m in zip(accounts,trades):
        if len(m)!=len(a['trades']) or abs(number(a['cash'])-1000-sum(m.values()))>1e-6:raise ValueError()
        p=a['position']
        position=None if p is None else dict(qty=number(p['qty']),ask=number(p['ask']),
            due=number(p['signal'])+number(p['due'])*60000,warning=bool(p.get('warning')))
        rows.append(dict(cash=a['cash'],closed=len(m),net=sum(m[k] for k in common),position=position))
    return dict(last=st['last'],paused=bool(st['paused']) or row['active'] not in (True,'t','true'),
                gap=bool(st['market']['errors']),count=len(common),rows=rows)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def read():
    dsn=os.environ['DATABASE_URL']
    host=urlsplit(dsn).hostname
    if not host or not host.endswith('.neon.tech') or clock()>=LOCK-10000:raise ValueError()
    req=Request('https://'+host+'/sql',data=b'{"query":"SELECT active,ledger FROM public.algo_paper WHERE id=1","params":[]}',
                headers={'Content-Type':'application/json','Neon-Connection-String':dsn})
    with build_opener(NoRedirect).open(req,timeout=8) as res:
        row,=json.load(res)['rows']
    return json.dumps(summary(row),allow_nan=False).encode()

cached=None
mutex=asyncio.Lock()
async def status():
    global cached
    async with mutex:
        if cached is None or clock()-cached[0]>=30000:
            cached=(clock(),await asyncio.to_thread(read))
        return cached[1]

async def app(scope,receive,send):
    if scope['type']=='lifespan':
        while True:
            event=await receive()
            if event['type']=='lifespan.startup':await send({'type':'lifespan.startup.complete'})
            elif event['type']=='lifespan.shutdown':
                await send({'type':'lifespan.shutdown.complete'})
                return
    if scope['type']!='http':return
    async def finish(code,body=b'',mime=b'application/json'):
        headers=[(b'content-type',mime),(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff'),
                 (b'access-control-allow-origin',b'https://achi1984.github.io'),
                 (b'content-security-policy',b"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")]
        await send({'type':'http.response.start','status':code,'headers':headers})
        await send({'type':'http.response.body','body':body})
    if scope['method']!='GET' or scope.get('query_string'):return await finish(404)
    if clock()>=LOCK:return await finish(410,b'2027 gesperrt',b'text/plain')
    path=scope['path']
    if path=='/':return await finish(200,Path(__file__).with_name('index.html').read_bytes(),b'text/html; charset=utf-8')
    if path=='/view.js':return await finish(200,Path(__file__).with_name('view.js').read_bytes(),b'text/javascript; charset=utf-8')
    if path!='/status':return await finish(404)
    try:body=await status()
    except Exception:return await finish(503)
    if clock()>=LOCK:return await finish(410)
    return await finish(200,body)

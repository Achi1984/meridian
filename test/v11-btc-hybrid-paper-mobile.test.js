import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createServer} from 'node:http';
import {readFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';

test('production Paper panel and expanded comparison fit 320px and 390px', {skip:!process.env.CHROME_PATH,timeout:60000}, async t=>{
  const root=new URL('../',import.meta.url);
  const fixture=JSON.parse(await readFile(new URL('test/fixtures/btc-hybrid-short-announcement.json',root)));
  // Actual verified pre-start publication, with the original immutable announcement.
  const actualPrestart={...fixture,...{"asOf":1796913280909,"publicationStatus":"verified_waiting_for_start","publication":{"announcementVersion":"43725c4f75a5f0e4f4bd0818630f57a5e267d197d7e8af70010fab83cd5ac61f","remoteCommit":"e816f61a04d367f72713a06bd087822afc0cebea","observedAt":1796861520302,"observedAtUtc":"2026-12-10T00:12:00.302Z"}}};
  const H=3600000;
  fixture.phase='forward';
  fixture.publicationStatus='verified';
  fixture.publication={announcementVersion:fixture.announcementVersion,remoteCommit:'a'.repeat(40),observedAt:fixture.announcedAt+1000};
  fixture.asOf=fixture.through=fixture.start+H;
  fixture.results=Object.fromEntries(['control','exception'].map(k=>[k,{totalNet:-1234.56,maxDrawdown:.034,fundingVerified:false}]));
  fixture.hourly=[{hour:fixture.start,through:fixture.through,observedAt:fixture.asOf,accounts:fixture.results}];
  const html=(await readFile(new URL('v11/index.html',root),'utf8')).replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,'')
    .replace('</body>',`<script type="module">
    document.querySelector('#app').hidden=false;
    document.querySelectorAll('.view').forEach(el=>{el.hidden=el.id!=='view-bots';el.classList.toggle('active',!el.hidden)});
    const report=location.search==='?waiting'?${JSON.stringify(actualPrestart)}:${JSON.stringify(fixture)};
    Date.now=()=>report.asOf;
    window.fetch=async url=>new Response(JSON.stringify(url.includes('btc-hybrid-short-exception.json')?report:{}));
    await import('./paper-status.js');
    document.querySelector('#paper-status-panel').open=true;
    </script></body>`);
  const files=new Map([['/v11/index.html',['text/html',html]]]);
  for(const path of ['v11/paper-status.js','public/css/m11-agent-status.css']) {
    files.set('/'+path,[path.endsWith('.js')?'text/javascript':'text/css',await readFile(new URL(path,root))]);
  }
  const server=createServer((req,res)=>{
    const file=files.get(req.url.split('?')[0]);
    res.writeHead(file?200:404,{'Content-Type':file?.[0] || 'text/plain'});res.end(file?.[1]);
  });
  server.listen(0,'127.0.0.1');await once(server,'listening');
  t.after(()=>server.close());
  const profile=await mkdtemp(join(tmpdir(),'hybrid-mobile-'));
  const child=spawn(process.env.CHROME_PATH,['--headless','--no-sandbox','--disable-dev-shm-usage','--disable-gpu',
    '--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
  t.after(async()=>{if(child.exitCode===null && child.kill())await once(child,'exit');await rm(profile,{recursive:true,force:true});});
  let port;
  for(let i=0;i<100&&!port;i++){
    try {port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];} catch {await new Promise(r=>setTimeout(r,100));}
  }
  assert.ok(port,'Chrome DevTools started');
  const pages=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  const ws=new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);
  await once(ws,'open');t.after(()=>ws.close());
  let id=0;
  const waiting=new Map();
  ws.addEventListener('message',e=>{
    const msg=JSON.parse(e.data),pending=waiting.get(msg.id);
    if(pending){waiting.delete(msg.id);if(msg.error)pending.reject(Error(msg.error.message));else pending.resolve(msg.result);}
  });
  const call=(method,params={})=>new Promise((resolve,reject)=>{
    waiting.set(++id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));
  });
  for(const [width,waiting] of [[320,false],[390,false],[390,true]]){
    await call('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:true});
    await call('Page.navigate',{url:'http://127.0.0.1:'+server.address().port+'/v11/index.html'+(waiting?'?waiting':'')});
    let dims;
    for(let i=0;i<100&&!dims;i++){
      const reply=await call('Runtime.evaluate',{returnByValue:true,expression:`(()=>{
        const panel=document.querySelector('#paper-status-panel');
        const details=panel?.querySelector('[data-strategy]');
        if(!details || details.querySelectorAll('p').length!==${waiting?2:5})return null;
        if(${waiting} && (!details.parentElement.textContent.includes('Wartet auf erste Teststunde') || details.parentElement.textContent.includes(' USDT'))) return null;
        details.open=true;
        return [innerWidth,document.documentElement.scrollWidth,panel.scrollWidth,panel.clientWidth,details.getBoundingClientRect().right];
      })()`});
      dims=reply.result.value;
      if(!dims)await new Promise(r=>setTimeout(r,50));
    }
    assert.ok(dims,'expanded production status rendered');
    assert.deepEqual(dims.slice(0,2),[width,width]);assert.ok(dims[2]<=dims[3] && dims[4]<=width,JSON.stringify(dims));
  }
});

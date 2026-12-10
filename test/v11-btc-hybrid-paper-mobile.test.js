import {test} from 'node:test';
import assert from 'node:assert/strict';
import {withMobileChrome} from './helpers/v11-cdp.mjs';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {once} from 'node:events';

test('production Paper panel and expanded comparison fit 320px and 390px', {skip:!process.env.CHROME_PATH,timeout:60000}, async t=>{
  const root=new URL('../',import.meta.url);
  const fixture=JSON.parse(await readFile(new URL('test/fixtures/btc-hybrid-short-announcement.json',root)));
  // Actual verified pre-start publication, with the original immutable announcement.
  const actualPrestart={...fixture,...{"asOf":1796913280909,"publicationStatus":"verified_waiting_for_start","publication":{"announcementVersion":"43725c4f75a5f0e4f4bd0818630f57a5e267d197d7e8af70010fab83cd5ac61f","remoteCommit":"e816f61a04d367f72713a06bd087822afc0cebea","observedAt":1796861520302,"observedAtUtc":"2026-12-10T00:12:00.302Z"}}};
  const scheduled=JSON.parse(await readFile(new URL('test/fixtures/btc-entry-quartile-scheduled.json',root)));
  const H=3600000;
  const quartile=structuredClone(scheduled);
  const end=quartile.start+H, account={equityUSDT:1000,realizedNetUSDT:0,openNetUSDT:0,
    openSide:0,closed:0,fundingVerified:true,unverifiedFundingHours:[]};
  Object.assign(quartile,{phase:'observing',asOf:end,through:end,coveredHours:1,
    batches:[{first:quartile.start,through:end,observedAt:end,catchupHours:0,receiptDigest:'1'.repeat(64)}],
    accounts:{original:account,quartile:account},comparison:{original:{open:0,closed:0,totalNet:0},standalone:{open:0,closed:0,totalNet:0}}});
  const noEntry={positionBefore:0,decision:'noOpportunity',reason:'setup',entered:false,exited:false,exitReason:null};
  quartile.latestDecision={hour:quartile.start,through:end,regime:'bear',setup:{eligible:false,reason:'4h-Trend fehlt'},
    arms:{original:noEntry,quartile:{...noEntry,positionBefore:-1,reason:'occupied'}}};
  quartile.accounts.quartile={...account,openSide:-1};
  quartile.comparison.standalone={open:1,closed:0,totalNet:0};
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
    const entry=location.search==='?waiting'?${JSON.stringify(scheduled)}:${JSON.stringify(quartile)};
    Date.now=()=>location.hash?entry.asOf:report.asOf;
    window.fetch=async url=>new Response(JSON.stringify(url.includes('btc-hybrid-short-exception.json')?report:url.includes('btc-entry-quartile-forward.json')?entry:{}));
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
  for(const [width,waiting,quartile] of [[320,false],[390,false],[390,true],[320,false,true],[390,true,true]]){
    const url='http://127.0.0.1:'+server.address().port+'/v11/index.html'+(waiting?'?waiting':'')+(quartile?'#btc-entry-quartile':'');
    await withMobileChrome(process.env.CHROME_PATH,width,url,async call=>{
      let dims;
      for(let i=0;i<100&&!dims;i++){
        const reply=await call('Runtime.evaluate',{returnByValue:true,expression:`(()=>{
          const panel=document.querySelector('#paper-status-panel');
          const details=panel?.querySelector(${JSON.stringify(quartile?'#btc-entry-quartile details':'[data-strategy="BTC-Hybrid · Short-Ausnahme"]')});
          if(!details || details.querySelectorAll('p').length!==${quartile?(waiting?3:6):(waiting?2:5)})return null;
          if(${quartile} && (!panel.open || !details.open || !details.parentElement.textContent.includes(${waiting?"'Start je 1.000 USDT'":"'Quartil '+new Intl.NumberFormat('de-AT',{maximumFractionDigits:2}).format(1000)+' USDT'"})))return null;
          if(${!quartile&&waiting} && (!details.parentElement.textContent.includes('Wartet auf erste Teststunde') || details.parentElement.textContent.includes(' USDT'))) return null;
          if(${quartile&&!waiting} && (!details.textContent.includes('4-Stunden-Trend fehlt') ||
              !details.textContent.includes('Shortposition gehalten')))return null;
          details.open=true;
          return [innerWidth,document.documentElement.scrollWidth,panel.scrollWidth,panel.clientWidth,details.getBoundingClientRect().right];
        })()`});
        dims=reply.result.value;
        if(!dims)await new Promise(r=>setTimeout(r,50));
      }
      if(!dims) {
        const state=await call('Runtime.evaluate',{returnByValue:true,expression:`[location.hash,document.querySelector('#paper-status-panel')?.innerText,[...document.querySelectorAll('[data-strategy]')].map(e=>[e.dataset.strategy,e.open,e.querySelectorAll('p').length])]`});
        assert.fail(JSON.stringify({width,waiting,quartile,state:state.result.value}));
      }
      assert.deepEqual(dims.slice(0,2),[width,width]);assert.ok(dims[2]<=dims[3] && dims[4]<=width,JSON.stringify(dims));
    });
  }
});

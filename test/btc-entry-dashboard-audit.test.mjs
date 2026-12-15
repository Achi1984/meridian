import {test} from 'node:test';
import assert from 'node:assert/strict';
import {classify,differences,expectedRow,validateJournal} from '../scripts/audit/btc-entry-dashboard.mjs';

const hour=3600000, start=Date.UTC(2026,11,10,16), through=start+hour;
function report(){
  const account={equityUSDT:1000,realizedNetUSDT:0,openNetUSDT:0,closed:0,openSide:0,
    fundingVerified:true,unverifiedFundingHours:[]};
  const group={totalNet:0,closed:0,open:0};
  return {version:'btc-entry-quartile-forward-v1',rules:{instrument:'BTC-USDT-SWAP',hours:672,startCashUSDT:1000},
    announcedAt:start-1000,announcementDigest:'b'.repeat(64),proof:{commit:'a'.repeat(40),
      observedAt:start-500,announcementDigest:'b'.repeat(64)},start,through,asOf:through,phase:'observing',coveredHours:1,
    initialCashUSDT:{original:1000,quartile:1000},accounts:{original:{...account},quartile:{...account}},
    comparison:{original:{...group},standalone:{...group}},catchupHours:0,pendingHours:0,gaps:[],
    batches:[{first:start,through,observedAt:through+100,receiptDigest:'c'.repeat(64),catchupHours:0}]};
}
test('visible zero balances reconcile; presentation mismatch and race have distinct outcomes',()=>{
  const r=report();validateJournal(r);
  const expected=expectedRow(r,through), visible={status:'Aktiv',summary:expected.summary,
    lines:[expected.through,expected.coverage,...expected.accounts]};
  assert.match(expected.through,/18:00 Wien$/);
  assert.match(expected.accounts[0],/Netto 0 USDT \(realisiert 0, offen 0\) · 0 offen · 0 geschlossen$/);
  assert.equal(classify({expected,visible},true,true).status,'pass');
  assert.equal(classify({expected,visible},false,false).status,'snapshot_race');
  assert.equal(classify({expected,visible},false,true).status,'mismatch');
  visible.lines[2]=visible.lines[2].replace('Netto 0','Netto 1');
  assert.deepEqual(classify({expected,visible},true,true).fields,['Original']);
});
test('independent nonzero marked account, stale status and incomplete inputs',()=>{
  const r=report();
  Object.assign(r.accounts.quartile,{equityUSDT:1003.5,realizedNetUSDT:4,openNetUSDT:-0.5,closed:2,openSide:-1});
  Object.assign(r.comparison.standalone,{totalNet:3.5,closed:2,open:1});validateJournal(r);
  const expected=expectedRow(r,through+2*hour+1);
  assert.equal(expected.status,'Veraltet');
  assert.match(expected.accounts[1],/Netto 3,5 USDT \(realisiert 4, offen -0,5\) · 1 offen \(Short\) · 2 geschlossen/);
  assert.deepEqual(differences(expected,{status:'Aktiv',summary:expected.summary,lines:[]}),
    ['status','through','coverage','Original','Quartil']);
  delete r.accounts.quartile.openNetUSDT;
  assert.throws(()=>validateJournal(r),e=>e.status==='missing_evidence');
  assert.throws(()=>validateJournal({...report(),batches:[]}),e=>e.status==='missing_evidence');
});

test('Chromium reads the expanded visible production row and detects altered amounts',
  {skip:!process.env.CHROME_PATH,timeout:60000},async t=>{
  const {createServer}=await import('node:http');
  const {readFile}=await import('node:fs/promises');
  const {once}=await import('node:events');
  const {withMobileChrome}=await import('./helpers/v11-cdp.mjs');
  const {readScreen}=await import('../scripts/audit/btc-entry-dashboard.mjs');
  const r={...report(),end:start+672*hour,announcedAt:start-1000};
  Object.assign(r.accounts.quartile,{equityUSDT:1003.5,realizedNetUSDT:4,openNetUSDT:-0.5,closed:2,openSide:-1});
  Object.assign(r.comparison.standalone,{totalNet:3.5,closed:2,open:1});
  const now=through+1000,js=await readFile(new URL('../v11/paper-status.js',import.meta.url));
  const html='<section class="view"><section class="card"><div id="bot-read-root"></div></section></section>'+
    '<script type="module">Date.now=()=>'+now+';window.fetch=async()=>new Response('+JSON.stringify(JSON.stringify(r))+');'+
    'await import("./paper-status.js");</script>';
  const server=createServer((req,res)=>{
    const module=req.url==='/paper-status.js';
    res.writeHead(200,{'Content-Type':module?'text/javascript':'text/html'});res.end(module?js:html);
  });
  server.listen(0,'127.0.0.1');await once(server,'listening');t.after(()=>server.close());
  await withMobileChrome(process.env.CHROME_PATH,390,'http://127.0.0.1:'+server.address().port+'/#btc-entry-quartile',async call=>{
    async function read(expression){
      const res=await call('Runtime.evaluate',{returnByValue:true,expression});
      assert.ok(!res.exceptionDetails);return res.result.value;
    }
    const expected=await read('('+expectedRow+')('+JSON.stringify(r)+','+now+')');
    let view;
    for(let i=0;i<80;i++){
      view=await read('('+readScreen+')()');if(view?.lines?.length)break;
      await new Promise(resolve=>setTimeout(resolve,50));
    }
    assert.deepEqual(differences(expected,view),[]);
    await read("const p=document.querySelector('#btc-entry-quartile details p:last-child');p.textContent=p.textContent.replace('Netto 3,5','Netto 8,5')");
    assert.deepEqual(differences(expected,await read('('+readScreen+')()')),['Quartil']);
  });
});

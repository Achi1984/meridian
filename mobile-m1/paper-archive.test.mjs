import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {ME1, STABLE, sources, parse, reportRows, stoppedStable, visibleAccounts} from './catalog.js'

const asOf='2026-12-15T20:00:00Z'
const stats=(r=0,dd=0)=>({returnPct:r,maxDrawdownPct:dd})
const warmup={id:'MERIDIAN-ME1-MONTH-END-FLOW',mode:'paper',orders:0,lastSession:'2026-12-15',
 asOf,missed:[],revisions:[],abortedAt:null,technicalRun:{scored:false},
 scored:{from:'2027-02-01',days:0,stats:{A:stats(),B:stats()}}}

test('pinned stopped reports expose their final balance, never a made-up result',()=>{
 const frozen={
  'btc-grid-paper':{accounts:{fixed:{equity:889.98}}},
  'btc-macd-ema200-forward':{accounts:{filtered:{equity:998}}},
  'xrp-confirmation-forward':{accounts:{'30m':{equity:984}}},
  'btc-scalp-paper':{balance:948.02,closed:192},
  'fib-swing-paper':{arms:{fib:{balances:{compound:1000}}}},
  'okx-rejection-paper':{control:{equity:999},historyFilter:{equity:1000}},
  'okx-swing-demo':{action:'pilot superseded'}
 }
 const rows=Object.entries(frozen).flatMap(([key,data])=>{
  assert.match(sources[key],/\/[0-9a-f]{40}\//)
  return parse(key,{asOf,...data}).rows
 })
 assert.deepEqual(visibleAccounts(rows),[])
 assert.deepEqual(visibleAccounts(rows,true).map(x=>x.equity),[889.98,998,984,948.02,1000,1000,999,null])
 assert.ok(rows.every(x=>x.net===null))
 const current={id:'Short'}
 assert.deepEqual(visibleAccounts([current,...rows],false,rows.map(x=>x.id)),[current])
})
test('ME1 before start has no return and invalid, non-paper or prematurely scored reports fail',()=>{
 assert.equal(sources[ME1].endsWith('paper-dashboard-data/meridian-forward-month-end.json'),true)
 assert.deepEqual(parse(ME1,warmup).rows.map(r=>r.net),[null,null])
 for(const change of [{mode:'live'},{orders:1},{id:'other'},{lastSession:'2026-12-16'},
   {technicalRun:{scored:true}},{scored:{...warmup.scored,days:1}},{abortedAt:'2026-12-15'}]){
  assert.throws(()=>parse(ME1,{...warmup,...change}))
 }
})
test('ME1 preserves close/open books, separates technical and scored periods, archives after stop',t=>{
 t.mock.method(Date,'now',()=>Date.parse('2027-03-01T22:00:00Z'))
 const run={...warmup,asOf:'2027-02-02T22:00:00Z',lastSession:'2027-02-02',
  scored:{from:'2027-02-01',days:1,stats:{A:stats(1.3,0),B:stats(-1,-1)}}}
 const tech={...warmup,asOf:'2027-01-05T22:00:00Z',lastSession:'2027-01-05'}
 assert.ok(parse(ME1,tech).rows.every(x=>x.net===null&&x.phase.includes('Techniklauf')))
 assert.deepEqual(visibleAccounts(parse(ME1,run).rows).map(x=>[x.net,x.dd]),[[1.3,0],[-1,-1]])
 run.abortedAt='2027-02-02'
 run.scored.stats.A=stats(-15,-15)
 assert.equal(visibleAccounts(parse(ME1,run).rows,true).length,2)
})

const encode=v=>new TextEncoder().encode(JSON.stringify(v))
const digest=v=>createHash('sha256').update(v).digest('hex')
const report=encode({paperOnly:true,asOf,arms:{
 baseline:{complete:true,liquidationEquityUSDT:'969.15',open:5},
 excludeUsdStablecoins:{complete:false,liquidationEquityUSDT:null}
}})
const state=encode({test:true})
const receipt={bot:STABLE,status:'stopped',stopped_at:'2026-12-16T00:00:00Z',
 manifest_sha256:'a'.repeat(64),report_sha256:digest(report),state_sha256:digest(state)}
const read=r=>async(url,mode)=>mode==='optional'?r:url.endsWith('-state.json')?state:report
test('an archive or disabled claim alone does not stop Stable A/B',async()=>{
 assert.equal(await stoppedStable(read(null)),null)
 for(const change of [{bot:'other'},{status:'archived'},{state_sha256:'b'.repeat(64)},
  {report_sha256:'c'.repeat(64)},{stopped_at:'2026-12-14T00:00:00Z'},{manifest_sha256:null}]){
  await assert.rejects(stoppedStable(read({...receipt,...change})))
 }
})
test('matching Stable A/B stop replaces both legacy comparisons only, no unpriced position booked at zero',async()=>{
 const legacy=['baseline','excludeUsdStablecoins','runner'].map(k=>({branch:'legacy-'+k,path:STABLE+'-state.json',role:'legacy'}))
 const reports=new Map([['v12',parse('v12-winners140',{as_of_ms:Date.parse(asOf),accounts:[],legacy})]])
 assert.equal(visibleAccounts(reportRows(reports)).length,3)
 reports.set(STABLE,await stoppedStable(read(receipt)))
 assert.equal(visibleAccounts(reportRows(reports)).length,1)
 assert.deepEqual(visibleAccounts(reportRows(reports),true).map(x=>x.equity),[969.15,null])
})
test('dashboard links lead to the authenticated web views',()=>{
 const html=readFileSync(new URL('../dashboard/index.html',import.meta.url),'utf8')
 for(const anchor of ['archiv','me1'])assert.ok(html.includes('href="../mobile-m1/#'+anchor+'"'))
})

test('completed carry and grid accounts preserve residual positions in the archive',()=>{
 const data={asOf,phase:'final',accounts:{always:{quantity:0.0066,exits:0,equity:999.05},filtered:{quantity:0,exits:0,equity:1000}}}
 assert.deepEqual(visibleAccounts(parse('btc-funding-carry',data).rows,true).map(x=>x.open),[1,0])
 assert.equal(visibleAccounts(parse('btc-funding-carry',{...data,phase:'running'}).rows).length,2)
 const grid={asOf,accounts:{model:{equity:878.04,cycles:0}},accountStates:{model:{btc:0.008}}}
 const [row]=visibleAccounts(parse('btc-grid-paper',grid).rows,true)
 assert.equal(row.open,1)
 assert.equal(row.closed,0)
 assert.match(row.note,/Bei Stopp offen/)
})

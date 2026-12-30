const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const context = vm.createContext({})
vm.runInContext(fs.readFileSync(__dirname+'/../Sources/Catalog.js','utf8'),context)
const at = 1767225600000
function project(rows, stamp=at) {
  return JSON.parse(context.decodeReport('research',JSON.stringify({as_of:stamp,research:{as_of:stamp,rows}}))).rows
}
const base={phase:'stress',variant:'LS01',net:0,trades:0,drawdown:0.03,ex_best:-2}
const rows=project([base,{...base,phase:'forward',variant:'LS010'},{...base,phase:'holdout',net:null,ex_best:null,drawdown:null},{...base,phase:'train'}])
assert.deepEqual(rows.map(x=>x.id),['stress:LS01','forward:LS010','holdout:LS01'])
assert.equal(rows[0].net,0)
assert.equal(rows[0].closed,0)
assert.equal(rows[0].maxDD,3)
assert.equal(rows[0].withoutBest,-2)
assert.equal(rows[2].net,null)
assert.equal(rows[2].maxDD,null)
assert.equal(rows[2].withoutBest,null)
assert.equal(project([{...base,drawdown:-1}])[0].maxDD,null)
assert.equal(project([{...base,trades:-1}])[0].closed,null)
assert.equal(project([{...base,trades:0.5}])[0].closed,null)
assert.throws(()=>project([base,base]))
assert.throws(()=>project([{...base,variant:'  '}]))
assert.throws(()=>project([base],1798761600000))
console.log('14 native dashboard assertions passed')
const edge = Date.UTC(2027,0)
const clock = t => vm.runInContext('Date.now=()=>'+t,context)
const mt = t => JSON.parse(context.decodeReport('mt',JSON.stringify({asOf:t,mode:'paper'})))
clock(edge-1)
assert.throws(()=>mt(edge))
assert.equal(mt(edge-1).at,edge-1)
clock(edge)
assert.equal(mt(edge).at,edge)
assert.throws(()=>mt(edge+1))
assert.throws(()=>project([base],edge))
assert.throws(()=>context.decodeReport('research',JSON.stringify({as_of:edge,research:{as_of:edge-1,rows:[base]}})))
assert.equal(project([base],edge-1).length,1)
const paths=JSON.parse(context.endpoints())
assert.match(paths.research,/\/[0-9a-f]{40}\/output\/report\.json$/)
assert.ok(!paths['v4-funding-spread-stage-b'])
assert.ok(paths.mt)
clock(Date.UTC(2028,2))
assert.equal(mt(Date.UTC(2028,1,29)).at,Date.UTC(2028,1,29))
assert.throws(()=>project([base],edge))
console.log('12 rolling monitoring/archive assertions passed')

clock(Date.UTC(2026,11,29))
function journal(key, report) {
  return JSON.parse(context.decodeReport(key,JSON.stringify(report))).rows
}
function wld(legs, instrument) {
  const ledger=legs.map((leg,i)=>({exit_bar_ms:at+i,net:1,fees:0.1,funding_paid:0.2,slippage:0.05,...leg}))
  return journal('wld-breakout-forward',{
    instrument,observed_ms:at+60000,start_ms:at,rules:{initial_usdt:1000},
    accounts:{baseline:{trades:ledger.length,net:ledger.length,ledger}}
  })[0].trades
}
assert.deepEqual(wld([{entry_ms:at},{entry_ms:at-1},{entry_ms:at+3},{entry_ms:String(at)}],
  'WLD-USDT-SWAP').map(t=>t.entryMS),[at,undefined,undefined,undefined])
const trades=wld([
  {side:1,entry_catchup:false,exit_catchup:false},
  {side:-1,entry_catchup:false,exit_catchup:true},
  {side:0,entry_catchup:true},
  {side:'1',entry_catchup:false},
  {side:true,entry_catchup:'false',exit_catchup:false},
  {exit_catchup:true},
  {side:-1}
],'WLD-USDT-SWAP')
assert.deepEqual(trades.map(t=>t.side),['LONG','SHORT',null,null,null,null,'SHORT'])
assert.deepEqual(trades.map(t=>t.catchup),[false,true,true,null,null,true,null])
assert.deepEqual(wld([{side:1}])[0],{at,net:1,fee:0.1,funding:-0.2,slip:0.05,side:null,catchup:null})
assert.throws(()=>wld([{side:-1}],'BTC-USDT-SWAP'),/WLD Instrument/)

const start=1795888800000
function compoundBot(unverifiedFundingHours) {
  return {
    compound:{closed:1,balance:1001,equity:1001,peak:1001},
    trades:[{exitBar:start+3600000,net:{compound:1},fees:{compound:0.1},funding:{compound:-0.2},unverifiedFundingHours}]
  }
}
const compound={instrument:'BTC-USDT-SWAP',start,asOf:start+7200000,cursor:start+3600000,
  bots:{Short:compoundBot([]),Long:compoundBot([start])}}
const bots=journal('compound',compound)
assert.deepEqual(bots.map(b=>[b.id,b.group,b.trades[0].side,b.trades[0].catchup,b.trades[0].uncertain]),[
  ['Short','Paper','SHORT',null,false],['Long','Archiv','LONG',null,true]
])
assert.throws(()=>journal('compound',{...compound,instrument:'WLD-USDT-SWAP'}),/Schema/)
console.log('6 trade direction and catch-up assertions passed')

// Primary short keeps two units to 99. Variant sells half at 98 and half at 100.
const fixture=structuredClone(compound)
const entryBar=1796310000000,exitBar=entryBar+3600000
fixture.asOf=exitBar+3600000
fixture.cursor=exitBar
Object.assign(fixture.bots.Short.trades[0],{entryBar,entryObservedAt:entryBar,entry:100,exitBar,exit:99,exitObservedAt:exitBar,
  fees:{compound:1},funding:{compound:0}})
fixture.shortExitComparison={
  version:1,start:entryBar,basis:'paired modeled exits at primary short compound quantity',
  policy:{riskMultipleAtClose:1,closeFractionAtNextOpen:0.5,remainderStop:'cost-adjusted entry plus existing Chandelier'},
  summary:{completedPairs:1,fundingVerifiedPairs:1,verifiedControlNet:1,verifiedChallengerNet:1.5,verifiedNetDifference:0.5},
  pairs:[{entryBar,entryObservedAt:entryBar,entry:100,qty:2,remainingQty:0,controlOpenNet:0,
    challengerOpenNet:0,triggerBar:entryBar,partialPending:false,fundingCompleteSoFar:true,challengerRealizedNet:1.5,pairedNetDifference:0.5,
    fundingComplete:true,unverifiedFundingHours:[],
    control:{entryBar,entry:100,exitBar,exit:99,fees:1,funding:0,net:1,unverifiedFundingHours:[]},
    legs:[{bar:exitBar,observedAt:exitBar,reason:'partial_next_open',qty:1,fill:98,fees:0.25,funding:0,net:1.75,fundingComplete:true},
      {bar:exitBar,observedAt:exitBar,reason:'stop',qty:1,fill:100,fees:0.25,funding:0,net:-0.25,fundingComplete:true}]}]
}
function decodeExit(d) {return JSON.parse(context.decodeReport('compound',JSON.stringify(d)))}
assert.equal(decodeExit(fixture).rows[0].trades[0].entryMS,entryBar)
assert.equal(bots[0].trades[0].entryMS,undefined)
assert.deepEqual(decodeExit(fixture).shortExits,{start:entryBar,through:exitBar,total:1,pairs:[
  {id:entryBar,control:1,trial:1.5,controlFee:1,trialFee:0.5,partial:true,priceDelta:0,fundingDelta:0}
]})
const explained=JSON.parse(JSON.stringify(fixture))
const exitPair=explained.shortExitComparison.pairs[0]
Object.assign(exitPair.legs[0],{fill:97,funding:-0.25,net:2.5})
Object.assign(exitPair,{challengerRealizedNet:2.25,pairedNetDifference:1.25})
Object.assign(explained.shortExitComparison.summary,{verifiedChallengerNet:2.25,verifiedNetDifference:1.25})
const attribution=decodeExit(explained).shortExits.pairs[0]
assert.equal(attribution.priceDelta,1)
assert.equal(attribution.fundingDelta,-0.25)
assert.equal(decodeExit(compound).shortExits,null)
const corruptions=[
  s=>s.version++,s=>s.policy.closeFractionAtNextOpen=0.8,s=>s.summary.verifiedControlNet++,
  s=>s.summary.fundingVerifiedPairs++,s=>s.pairs[0].remainingQty=1,s=>s.pairs[0].control.net++,
  s=>s.pairs[0].control.entryBar--,s=>s.pairs[0].legs[0].fill++,s=>s.pairs[0].legs[1].fees=-1,
  s=>s.pairs[0].legs[0].fundingComplete=false,s=>s.pairs[0].unverifiedFundingHours=[1],
  s=>s.pairs[0].legs[0].observedAt=fixture.asOf+1,s=>s.pairs[0].triggerBar++,
  s=>{s.pairs.push(s.pairs[0]);s.summary.completedPairs++},
  (s,d)=>d.bots.Short.trades[0].funding.compound++,s=>s.pairs[0].legs[0].qty++,
  s=>s.pairs[0].legs[1].bar++,s=>s.active={entryBar},s=>s.pairs[0].fundingCompleteSoFar=false,
  s=>s.pairs[0].partialPending=true,s=>s.pairs[0].entryObservedAt=exitBar+1,
  s=>s.pairs[0].legs[0].observedAt++,s=>s.start++,
  s=>{s.pairs=[];for(const k of Object.keys(s.summary))s.summary[k]=0}
]
for(const mutate of corruptions){
  const copy=structuredClone(fixture)
  mutate(copy.shortExitComparison,copy)
  const report=decodeExit(copy)
  assert.equal(report.shortExits,null)
  assert.equal(report.rows[0].net,1)
}
const gap=structuredClone(fixture)
gap.shortExitComparison.pairs[0].fundingComplete=false
gap.shortExitComparison.pairs[0].unverifiedFundingHours=[entryBar]
Object.assign(gap.shortExitComparison.summary,{
  fundingVerifiedPairs:0,verifiedControlNet:0,verifiedChallengerNet:0,verifiedNetDifference:0})
assert.deepEqual(decodeExit(gap).shortExits,{start:entryBar,through:exitBar,total:1,pairs:[]})
console.log('BTC exit comparison passed, including '+corruptions.length+' inconsistent reports')

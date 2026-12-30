import {test} from 'node:test'
import assert from 'node:assert/strict'
import {observe,decode,phaseAt} from './engine.mjs'
const H=3600000,D=24*H,T=1798588800000
const pair=(id,control=1,trial=2,trialFee=.1)=>({id,closedAt:id+H,control,trial,controlFee:.1,trialFee,notional:200,riskUSDT:5})
const data=()=>({through:T,start:T-50*D,pairs:Array.from({length:6},(_,i)=>pair(T-(42-i*7)*D+2*H))})
const decisions=s=>s.pairs.map(p=>({at:p.id-H,phase:'bear',choice:'basis',reason:'history'}))
test('weekly gate, regime gate, drawdown and doubled fees',()=>{
  const s=data(),log=decisions(s)
  assert.equal(observe(s,'bear',log,T).report.choice,'partial')
  assert.equal(observe(s,'bull',log,T).report.reason,'phase')
  assert.equal(observe(s,'unknown',log,T).report.reason,'phase')
  assert.equal(observe(s,'bear',log.slice(0,2),T).report.reason,'phase')
  assert.equal(observe({...s,start:T-41*D},'bear',log,T).report.reason,'history')
  s.pairs[1].trialFee=2
  assert.equal(observe(s,'bear',log,T).report.reason,'cost')
  s.pairs[1].trialFee=.1
  s.pairs.push(pair(T-3*H,0,-.5))
  assert.equal(observe(s,'bear',log,T).report.reason,'drawdown')
  s.pairs[0].trial=0
  assert.equal(observe(s,'bear',log,T).report.reason,'weekly')
  s.pairs.shift()
  assert.equal(observe(s,'bear',log,T).report.reason,'coverage')
})
test('prospective, immutable, no backfilling after stale or invalid data',()=>{
  const s=data(),log=decisions(s),first=observe(s,'bear',log,T)
  assert.equal(first.report.switched,0)
  assert.equal(first.log.length,7)
  assert.equal(log.length,6)
  assert.throws(()=>observe(s,'bear',first.log,T))
  s.through=T+6*H
  s.pairs.push(pair(T+H,1,3,.3),pair(T+4*H))
  const second=observe(s,'bear',first.log,s.through)
  assert.equal(second.report.switched,1)
  assert.equal(second.report.missed,1)
  assert.equal(second.report.pairs,7)
  assert.ok(Math.abs(second.report.net-second.report.control-.2)<1e-8)
  assert.ok(Math.abs(second.report.stress-second.report.controlStress-.18)<1e-8)
  const pause=observe(null,'unknown',first.log,T+1)
  assert.equal(pause.report.choice,'paused')
  assert.equal(observe(s,'bear',pause.log,s.through).report.switched,0)
  assert.equal(observe(s,'bear',first.log,T+9*H).report.reason,'stale')
  assert.equal(observe(s,'bear',[],s.through).report.pairs,0)
})
test('no future or expired regime and no unverified input',()=>{
  const b={day:T,fetched:T+1,asof:'2026-12-29',count:30,score:42,phase:'bear',watch:false,
    btc30:1,ethbtc30:2,breadth7:3,beat_btc90:4,passed:0,
    criteria:{btc30:false,ethbtc30:false,breadth7:false,beat_btc90:false}}
  assert.equal(phaseAt(b,T+2),'bear')
  assert.equal(phaseAt(b,T),'unknown')
  assert.equal(phaseAt(b,T+31*H),'unknown')
  assert.equal(decode({},T),null)
  assert.throws(()=>observe(data(),'bear',[{at:T+1,phase:'bear',reason:'qualified',choice:'partial'}],T))
})
test('paused and unknown paper versions rejected before touching journals',()=>{
  const base={instrument:'BTC-USDT-SWAP',start:1795888800000,asOf:T,cursor:T,
    get shortExitComparison(){throw Error('must not inspect')}}
  assert.equal(decode(Object.assign(Object.create(base),{version:1,phase:'stopped'}),T),null)
  assert.equal(decode(Object.assign(Object.create(base),{version:2,phase:'running'}),T),null)
})

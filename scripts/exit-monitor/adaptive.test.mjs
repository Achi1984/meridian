import {test} from 'node:test'
import assert from 'node:assert/strict'
import {attach,healthy} from './adaptive.mjs'
const H=3600000,D=24*H,day=1798588800000,at=day+H
const receipt=(time,weight=0)=>({at:time,choice:'partial',reason:'qualified',phase:'bear',weight,day:Math.floor(time/D)*D})
function setup(){
  const pairs=Array.from({length:10},(_,i)=>({id:day-(10-i)*D+2*H,closedAt:day-(10-i)*D+4*H,
    riskUSDT:5,notional:200,control:1,trial:3,controlFee:.1,trialFee:.3}))
  const log=pairs.map(p=>receipt(p.id-H))
  const report={at,through:day,version:1,mode:'shadow',choice:'partial',reason:'qualified',phase:'bear',metrics:{quality:'ok',budget:'hold'}}
  log.push({at,choice:'partial',reason:'qualified',phase:'bear'})
  const compute=()=>{attach({report,log},{pairs,through:day},day);return report.adaptive}
  return {report,pairs,log,compute}
}
test('prospective weighting and shrunk base win rate',()=>{
  const {compute,log,report}=setup()
  log[0].weight=25
  const a=compute()
  assert.equal(a.weight,25)
  assert.equal(a.previous,'bear')
  assert.equal(a.winScore,12/14)
  assert.equal(a.mixed,1.05)
  assert.equal(a.reference,1)
  assert.ok(Math.abs(a.stress-.945)<1e-10)
  assert.ok(healthy(report,log,at))
  assert.ok(!healthy(report,log,at+2*H))
  log.at(-1).weight=0
  assert.ok(!healthy(report,log,at))
})
test('new regime, missing history or bad evidence cannot grant weight',()=>{
  for(const mut of [
    x=>x.log.at(-2).phase='bull',x=>delete x.log[0].weight,x=>x.log[0].at-=H,
    x=>x.report.choice='basis',x=>x.report.metrics=null,x=>x.pairs[1].trialFee=40]){
    const x=setup();mut(x);assert.equal(x.compute().weight,0)
  }
  const x=setup();x.log.at(-2).phase='bull'
  const a=x.compute()
  assert.equal(a.state,'changed')
  assert.equal(a.entries,9)
  assert.equal(a.winScore,null)
})
test('no hindsight from prior outcomes, paused input or equal timestamp',()=>{
  const x=setup()
  x.log[0].at=x.pairs[0].id
  x.log[1].choice='paused'
  assert.equal(x.compute().settled,8)
  const y=setup()
  y.log[0].weight=100
  assert.throws(y.compute)
  const z=setup()
  z.report.choice='paused'
  assert.equal(z.compute().weight,null)
  assert.equal(healthy(z.report,z.log,at),false)
})
test('health fails on partial data, incompatible verdict or incomplete model',()=>{
  for(const mut of [x=>x.report.metrics.quality='incomplete',x=>delete x.report.adaptive.entries,
    x=>x.report.reason=x.log.at(-1).reason='invalid']){
    const x=setup();x.compute();mut(x)
    assert.equal(healthy(x.report,x.log,at),false)
  }
  const x=setup()
  x.log.splice(-1,0,{...receipt(day),phase:'bull'})
  assert.throws(x.compute)
})
test('a late older barometer cannot authorize weight',()=>{
  const x=setup()
  x.log.splice(-1,0,{...receipt(day),phase:'bull'})
  assert.throws(()=>attach({report:x.report,log:x.log},{pairs:x.pairs,through:day},day-D))
})

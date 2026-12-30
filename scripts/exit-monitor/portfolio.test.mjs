import {test} from 'node:test'
import assert from 'node:assert/strict'
import {allocate,portfolioHealthy} from './portfolio.mjs'
const H=3600000, D=24*H, at=1798588800000
const receipt=(time,phase='bear',weight=50)=>({
  at:time,day:Math.floor(time/D)*D,choice:'basis',reason:'history',phase,
  portfolio:{version:1,through:time,capped:false,btc:weight,wld:50,reserve:50-weight,
    btcReason:weight===50?'eligible':weight===25?'decline':'sample',wldReason:'eligible'}
})
function fixture(){
  const report={at,through:at,choice:'basis',phase:'bear',adaptive:{state:'stable'},
    metrics:{quality:'ok',budget:'hold'}}
  const input={through:at,btc:[],wld:[]},log=[]
  for(const days of [40,36,32,28,24,18,14,10,6,2]) {
    for(const [name,offset] of [['btc',1],['wld',8]]){
      const entry=at-days*D+offset*H
      log.push(receipt(entry-H))
      input[name].push({entry,exit:entry+H,net:2,fee:0.1,risk:2,notional:100})
    }
  }
  log.push({at,phase:'bear',choice:'basis'})
  const run=()=>report.portfolio=allocate({report,log},input)
  return {report,input,log,run}
}
test('simultaneous forward comparisons at equal planned risk, strict sample minimum and fee stress',()=>{
  const x=fixture(),p=x.run()
  assert.ok(portfolioHealthy(x.report,x.log,at))
  assert.equal(p.btc.weight,50);assert.equal(p.wld.weight,50);assert.equal(p.reserve,0)
  assert.equal(p.comparison.net,5);assert.equal(p.comparison.equalNet,5)
  assert.equal(p.comparison.stress,4.75)
  const y=fixture()
  y.log[0].phase='bull'
  const q=y.run()
  assert.equal(q.btc.bull.older,1);assert.equal(q.btc.bear.older,4)
  assert.equal(q.btc.reason,'sample');assert.equal(q.reserve,50)
  assert.equal(q.comparison.net,5) // Changing today's weight cannot rewrite yesterday.
})
test('no hindsight, no backfill and no return on reserve',()=>{
  const x=fixture()
  for(const r of x.log.slice(0,-1))delete r.portfolio
  const p=x.run()
  assert.equal(p.comparison,null);assert.equal(p.reserve,100);assert.equal(p.skipped,0)
  assert.ok(portfolioHealthy(x.report,x.log,at))
  const y=fixture()
  y.log[2].portfolio=null
  y.log[4].at-=H; y.log[4].portfolio.through-=H
  y.log[6].at+=H
  y.log[8].portfolio.through-=2*H
  y.log[10]=receipt(y.log[10].at,'bear',0)
  const q=y.run()
  assert.equal(q.skipped,4);assert.equal(q.comparison.count,16)
  assert.equal(q.comparison.net,3.75);assert.equal(q.comparison.equalNet,4)
})
test('degradation, fee sensitivity, absolute loss and phase veto are separate',()=>{
  for(const [net,expected,weight] of [[0.8,'decline',25],[1,'eligible',50],[0.06,'cost',0],[-1,'loss',0]]){
    const x=fixture()
    x.input.btc.slice(5).forEach(t=>t.net=net)
    const p=x.run()
    assert.equal(p.btc.reason,expected);assert.equal(p.btc.weight,weight)
    assert.equal(p.wld.weight,50);assert.equal(p.reserve,50-weight)
    assert.ok(portfolioHealthy(x.report,x.log,at))
  }
  const x=fixture()
  x.report.adaptive.state='changed'
  assert.equal(x.run().reserve,100)
})
test('shared losses or exit-bar overlap cut both sleeves, including current day',()=>{
  const x=fixture()
  x.input.btc.at(-1).exit=x.input.wld.at(-1).entry
  const p=x.run()
  assert.equal(p.overlaps,1);assert.equal(p.btc.reason,'cap');assert.equal(p.wld.weight,25)
  const y=fixture()
  for(const name of ['btc','wld'])y.input[name].at(-1).net=-1
  const q=y.run()
  assert.equal(q.commonLossDays,1);assert.equal(q.reserve,50)
  assert.equal(q.comparison.drawdown,q.comparison.equalDrawdown)
  assert.ok(q.comparison.drawdown>0)
  const z=fixture()
  z.report.metrics.budget='shared_cap'
  assert.equal(z.run().reserve,50)
})
test('exposure is capped at sleeve cash, corrupted or stale observations cannot pass health',()=>{
  const x=fixture()
  x.input.btc[0].notional=1000
  assert.equal(x.run().comparison.net,4.85)
  assert.ok(!portfolioHealthy(x.report,x.log,at+2*H))
  assert.ok(!portfolioHealthy(x.report,x.log,at-1))
  assert.ok(portfolioHealthy(x.report,x.log,at))
  for(const mutate of [p=>p.reserve=20,p=>p.btc.weight=75,p=>p.wld.bear.olderMean=99,
    p=>p.btc.bull.stress=1,p=>p.comparison.count++,p=>p.comparison.stress=999]) {
    const copy=structuredClone(x.report)
    mutate(copy.portfolio)
    assert.equal(portfolioHealthy(copy,x.log,at),false)
  }
  const y=fixture()
  y.log[0].portfolio.reserve=99
  assert.throws(y.run)
})
test('same cap after gains, no oversized exposure from earlier gains',()=>{
  const x=fixture()
  for(const t of x.input.btc)t.notional=1000
  assert.equal(x.run().comparison.net,3.5)
  const y=fixture()
  y.log[0].portfolio.btcReason=['eligible']
  assert.throws(y.run)
})

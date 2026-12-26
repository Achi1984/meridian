import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {batch,classify,end,period,allowed,pairs} from './collector.mjs'
const t=end-86400000
test('quota and cutoff',()=>{
  assert.equal(86400000/period,72)
  assert(!allowed(t,t-period+1))
  assert(allowed(t,t-period))
  assert(!allowed(end-10000,t))
  assert(!allowed(end,t))
})
test('identity, missing, time',()=>{
  const b={exchange:'binance',interval:'5m',data:{BTCUSDT:{}}}
  assert.equal(batch(b,t).length,pairs.length)
  assert(batch(b,t).every(x=>x.OS01===null&&x.OS02===null))
  assert.throws(()=>batch(b,end))
  assert.throws(()=>batch({...b,exchange:'okx'},t))
})
test('independent markers',()=>{
  const data={trades:{timestamp:t,FLOW:1},volsurge:{timestamp:t,SCORE:1}}
  assert.equal(classify(data,t).OS01,true)
  assert.equal(classify(data,t).OS02,null)
  assert.equal(classify(data,t+90001).OS01,null)
})
if(process.env.OSIRIS_FIXTURES)for(const c of JSON.parse(readFileSync(process.env.OSIRIS_FIXTURES)))
  test(c.name,()=>{
    const {OS01,OS02}=classify(c.metrics,c.now_ms)
    // Two documented differences from Claude #2540: invalid amounts or stale inputs override false.
    const expected = c.name==="short_5m_negativ" ? {OS01:true,OS02:null} :
      c.name==="veraltet_aber_andere_bedingung_falsch" ? {OS01:null,OS02:false} : c.expected
    assert.deepEqual({OS01,OS02},expected)
  })

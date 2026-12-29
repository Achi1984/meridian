const assert=require('node:assert/strict')
const {inspect,project}=require('./diagnose.cjs')
const now=Date.now()-100
const sample=(sync,edit={})=>JSON.stringify({private:true,data:{pionexAccountSync:sync,
  pionexAccount:{walletStatus:'OK',walletObservedAt:now,wallet:{totalInUsdt:187654},...edit},
  unrelated:'private-canary'}})
const ok={status:'OK',lastSuccessAt:now,lastAttemptAt:now,error:'APIKEY_EXPIRED'}
const bad=sample({...ok,status:'ERROR',error:'pionex_read_api_APIKEY_EXPIRED:private-canary'})
assert.deepEqual(project(bad),{source:'KEY_EXPIRED',attemptMinutes:0,successMinutes:0,coverage:'UNKNOWN'})
assert.equal(project(sample({status:'ERROR',error:'pionex_bot_api_APIKEY_EXPIRED:Apikey has expired'})).source,'KEY_EXPIRED')
assert.equal(project(sample(ok)).source,'FRESH')
assert.equal(project(sample(ok,{walletObservedAt:now-900000})).source,'STALE')
assert.equal(project(sample(ok,{walletObservedAt:now+60000})).source,'NO_TIME')
assert.equal(project(sample(ok,{wallet:{}})).source,'NO_VALUE')
assert.equal(project(sample(ok,{walletStatus:'ERROR',walletError:'APIKEY_EXPIRED'})).source,'KEY_EXPIRED')
assert.equal(project(sample(null)).source,'NO_SYNC')
assert.equal(project(sample({status:'DISABLED_MISSING_CREDENTIALS'})).source,'NOT_CONFIGURED')
assert.equal(project(sample({status:'ERROR',error:'other:APIKEY_EXPIRED'})).source,'SYNC_FAILED')
assert.throws(()=>project('{"private":false,"data":{}}'))
async function test(){
  assert.deepEqual(await inspect(''),{error:'ACCESS_REQUIRED'})
  const result=await inspect('private-canary',async(url,o)=>{
    assert.equal(new URL(url).pathname,'/api/private/dashboard')
    assert.equal(o.method,'GET')
    assert.equal(o.redirect,'error')
    return new Response(bad)
  })
  assert.deepEqual(result,project(bad))
  for(const [status,code] of [[401,'ACCESS_DENIED'],[403,'ACCESS_DENIED'],[500,'GATEWAY'],[200,'INVALID_RESPONSE']]){
    assert.deepEqual(await inspect('demo',async()=>new Response('private-canary',{status})),{error:code})
  }
  assert.deepEqual(await inspect('demo',async()=>new Response('a'.repeat(2097153))),{error:'TOO_LARGE'})
  assert.deepEqual(await inspect('demo',async()=>{throw Error('private-canary')}),{error:'UNREACHABLE'})
  console.log('19 diagnostic cases passed')
}
test().catch(()=>{console.error('Diagnostic regression');process.exitCode=1})

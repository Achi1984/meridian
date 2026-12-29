const vm = require('node:vm')
const assert = require('node:assert/strict')
const sandbox = vm.createContext({})
vm.runInContext(require('node:fs').readFileSync(__dirname+'/../Sources/Catalog.js','utf8'),sandbox)
const now=Date.now()-100
const row={buOrderType:'futures_lite',buOrderId:'test',cateType:'lite',investmentToken:'USDT',
 dynamicMargin:0,investmentAmount:99,source:'PIONEX_WALLET_READ_API'}
function project(edit){
 const a={walletStatus:'OK',walletObservedAt:now,walletBotRisk:{supportedScope:{identityComplete:true}},
  wallet:{botScopeCategoriesVerified:true,botPaginationComplete:true,botEntries:[{...row}]}}
 edit(a)
 const data={pionexAccount:a,pionexAccountSync:{status:'OK'},research:'forbidden'}
 const result=sandbox.depotProjection(JSON.stringify({private:true,data}),'','','','',String(now),'')
 assert(!result.includes('forbidden'))
 return JSON.parse(result).margin
}
assert.deepEqual(project(()=>{}),{observed:now,rows:[{id:'test',token:'USDT',category:'lite',value:0}]})
for(const edit of [
 a=>a.walletObservedAt=now-900000,a=>a.walletObservedAt=now+60000,
 a=>a.wallet.botEntries.push(row),a=>a.wallet.botPaginationComplete=false,
 a=>a.walletBotRisk.supportedScope.identityComplete=false,
 a=>a.wallet.botEntries[0].dynamicMargin=null,a=>a.wallet.botEntries[0].termsConflict=true,
 a=>a.wallet.botEntries[0].dynamicMargin=-1,a=>a.walletStatus='ERROR'
])assert.equal(project(edit),undefined)
console.log('10 margin projection cases passed')

const positions=[['LONG',91],['SHORT',109],['LONG',90],['SHORT',110],['LONG',89],['SHORT',111]]
 .map(([side,liquidationPrice],i)=>({positionId:'hidden-id-'+i,symbol:'BTC_USDT',source:'PIONEX_FUTURES_READ_API',side,markPrice:100,liquidationPrice}))
function view13(rows,at=now,monitor){
 const data={pionexAccountSync:{status:'OK'},pionexLiquidationMonitor:monitor,
  pionexAccount:{source:'PIONEX_READ_API',readOnly:true,positionsObservedAt:at,snapshotAt:now,futuresPositions:rows}}
 const raw=sandbox.depotProjection(JSON.stringify({private:true,data}),'','','','',String(now),'')
 assert(!raw.includes('hidden-id-'))
 return JSON.parse(raw)
}
const sample13=view13(positions)
assert.deepEqual(sample13.futures.rows.map(r=>r.distance),[9,9,10,10,11,11])
assert.equal(sample13.risk.alerts.length,2)
assert.equal(sample13.risk.full,false)
assert.equal(view13([...positions,positions[0]]).futures.rows.length,5)
assert.equal(view13(positions,now-900000).futures,undefined)
assert.equal(view13(positions,now+60000).futures,undefined)
const parallel=view13(positions,now,{checkedAt:now,thresholdPct:10,status:'OK',coverageComplete:true,checkedCount:6,unknownCount:0,alerts:[]})
assert.equal(parallel.risk.full,true)
assert.equal(parallel.futures.rows[0].distance,9)
console.log('Build 13 position projection passed')

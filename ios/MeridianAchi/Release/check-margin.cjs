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

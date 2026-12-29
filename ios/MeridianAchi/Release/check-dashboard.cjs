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

// An archive is display-only, even for an outage shorter than the valuation window.
const t=Date.now()-1000, old=t-2540*60000
const point={authorityVersion:'PIONEX_FRESH_V1',scope:'PIONEX',source:'PIONEX_WALLET_READ_API',
 currency:'USD/USDT',sourceAt:old,timestamp:old+60000,valueUsd:123.45}
const journal={source:'POSTGRES_PIONEX_HISTORY',version:'PIONEX_HISTORY_V1',scope:'PIONEX',
 currency:'USD/USDT',excludedPoints:0,points:[point]}
function read(archive,account=null,status='ERROR'){
 const raw=JSON.stringify({private:true,data:{pionexAccount:account,pionexAccountSync:{status,lastAttemptAt:t,error:'APIKEY_EXPIRED'}}})
 return JSON.parse(context.depotProjection(raw,'','',JSON.stringify({price:1.02,time:t}),'',String(t),'','','','',JSON.stringify(archive)))
}
const outage=read(journal)
assert.deepEqual(outage.lastPionex,{value:123.45,at:old,unit:'USDT',source:'Wallet-Archiv'})
assert.equal(outage.accounts[0].usd,null)
assert.equal(outage.healthCode,'KEY_EXPIRED')
assert.equal(outage.risk,undefined)
assert.deepEqual(outage.history,[])
assert.deepEqual(outage.pionexHistory,[])
const recent=read({...journal,points:[{...point,sourceAt:t,timestamp:t,valueUsd:0}]})
assert.equal(recent.accounts[0].usd,null)
assert.equal(recent.lastPionex.value,0)
for(const change of [{sourceAt:t+100000,timestamp:t+100000},{valueUsd:-1},{valueUsd:null},{scope:'OTHER'},
 {sourceAt:t-31*86400000,timestamp:t-31*86400000},{timestamp:old+900000},{source:'OTHER'}])
 assert.equal(read({...journal,points:[{...point,...change}]}).lastPionex,null)
assert.equal(read({...journal,excludedPoints:1}).lastPionex,null)
assert.equal(read({...journal,points:[{...point,valueUsd:42},point]}).lastPionex,null)
const wallet={source:'PIONEX_READ_API',readOnly:true,walletStatus:'OK',walletObservedAt:t,wallet:{totalInUsdt:200}}
assert.equal(read(journal,wallet).accounts[0].usd,null)
assert.equal(read(journal,wallet).lastPionex.at,t)
assert.equal(read(journal,wallet,'OK').accounts[0].usd,204)
assert.equal(read(journal,wallet,'OK').healthCode,'FRESH')
console.log('21 archive and recovery assertions passed')

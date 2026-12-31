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

// A successful balance read is not proof of complete liquidation coverage.
function partial(change=()=>{}){
 const m={checkedAt:now,attemptAt:now,thresholdPct:10,status:'PARTIAL',alerts:[],
  coverageComplete:false,checkedCount:11,unknownCount:1,unknownReasons:{LITE_SYMBOL:1},
  liteCoverage:{total:1,checked:0}}
 const a={walletStatus:'OK',walletObservedAt:now,wallet:{totalInUsdt:1},
  liteSources:{contracts:0,list:'NULL_RESULTS',accountDetail:'NULL_POSITIONS',secret:'PRIVATE_CANARY'}}
 const sync={status:'OK',lastAttemptAt:now,lastSuccessAt:now}
 change(m,a,sync)
 const data={pionexAccount:a,pionexAccountSync:sync,pionexLiquidationMonitor:m}
 const json=sandbox.depotProjection(JSON.stringify({private:true,data}),'','','','',String(now),'')
 assert(!json.includes('PRIVATE_CANARY'))
 return JSON.parse(json).risk
}
assert.deepEqual(partial().liteGap,{total:1,checked:0,reason:'LITE_SYMBOL',listsUntil:now+900000})
assert.equal(partial().openCount,1)
for(const change of [
 (m,a,s)=>s.lastSuccessAt--,(m,a)=>a.walletObservedAt-=900000,
 (m,a)=>{delete a.walletObservedAt;a.updatedAt=now},
 (m,a)=>delete a.wallet,(m,a)=>a.liteSources.contracts=1,
 m=>delete m.attemptAt,m=>m.unknownReasons={LITE_BOUND:1}
])assert.equal(partial(change).liteGap.listsUntil,null)
for(const change of [m=>m.unknownReasons={LITE_PRIVATE_CANARY:1},m=>m.unknownReasons.LITE_SIDE=1])
 assert.equal(partial(change).liteGap.reason,null)
for(const change of [m=>m.liteCoverage.total=2,m=>m.liteCoverage.checked=-1,
 m=>m.unknownCount='1',m=>Object.assign(m,{status:'OK',coverageComplete:true,unknownCount:0})])
 assert.equal(partial(change).liteGap,undefined)
assert.equal(partial(m=>m.checkedAt-=1800000),undefined)
const warning=partial(m=>{
 m.status='ALERT_PARTIAL'
 m.alerts=[{kind:'position',side:'LONG',symbol:'BTC',markPrice:100,liquidationPrice:95,distancePct:5}]
})
assert.equal(warning.full,false)
assert.equal(warning.alerts[0].distance,5)
assert.equal(warning.liteGap.checked,0)
console.log('Futures Lite coverage, expiry, privacy and alert checks passed')
assert.equal(partial(m=>Object.assign(m,{status:'OK',coverageComplete:true,unknownCount:0})).full,false)

function stopView(edit) {
 const entry={...positions[1],avgPrice:103,stopEvidence:{source:'PIONEX_POSITION_CLOSE_V1',symbol:'BTC_USDT',side:'SHORT',stop:102,basis:'MARKPRICE',observed:now}}
 const a={source:'PIONEX_READ_API',readOnly:true,positionsObservedAt:now,snapshotAt:now,futuresPositions:[entry],futuresPositionsComplete:true}
 edit(a,entry)
 const data={pionexAccountSync:{status:'OK'},pionexAccount:a}
 const raw=sandbox.depotProjection(JSON.stringify({private:true,data}),'','','','',String(now),'')
 assert(!raw.includes('hidden-id-'))
 return JSON.parse(raw)
}
const withSL=stopView(()=>{})
assert.equal(withSL.verifiedStops.length,1)
assert.equal(withSL.risk.alerts.length,1)
for(const edit of [
 a=>a.futuresPositionsComplete=false, (a,e)=>e.stopEvidence.symbol='OTHER',
 (a,e)=>e.stopEvidence.stop=0,(a,e)=>e.stopEvidence.observed=now+1000,
 (a,e)=>e.stopEvidence.side='LONG',(a,e)=>e.stopEvidence.basis='UNKNOWN',
 (a,e)=>e.stopEvidence.observed=now-300000,
 (a,e)=>a.futuresPositions.push({...e,positionId:'other-id'})
])assert.equal(stopView(edit).verifiedStops.length,0)
console.log('Position-bound stop evidence, expiry and alarm independence passed')
const noLiq=stopView((a,e)=>{e.liquidationPrice=null})
assert.equal(noLiq.verifiedStops.length,1)
assert.equal(noLiq.futures.rows.length,0)
assert.equal(noLiq.risk,undefined)
for(const edit of [
 (a,e)=>e.markPrice=null,(a,e)=>e.stopEvidence.stop=99,
 (a,e)=>e.positionId='',(a,e)=>e.source='UNKNOWN',
 (a,e)=>a.futuresPositions.push({...e,symbol:'OTHER'}),
 (a,e)=>a.readOnly=false,(a,e)=>a.positionsObservedAt=now-300000
])assert.equal(stopView(edit).verifiedStops?.length??0,0)
const withoutPosition=stopView(a=>{
 a.futuresPositions=null
 a.stopReadStatus='TRIGGERS_WITHOUT_POSITION'
})
assert.deepEqual(withoutPosition.stopProbe,{status:'TRIGGERS_WITHOUT_POSITION',at:now})
assert.equal(withoutPosition.verifiedStops,undefined)
assert.equal(stopView(a=>a.stopReadStatus='private-data').stopProbe,undefined)
assert.equal(stopView(a=>{a.snapshotAt=now-300000;a.stopReadStatus='STALE'}).stopProbe,undefined)
console.log('Stops without liquidation, redacted availability and expiry passed')
assert.equal(stopView(a=>a.stopReadStatus='MATCHED').verifiedStops.length,1)
for(const status of ['NO_ACTIVE_TRIGGERS','TRIGGERS_WITHOUT_POSITION','STALE','INCOMPLETE',
                     'UNAVAILABLE','NO_MATCH','NO_FRESH_POSITION_TIME',null,'OTHER']){
 const conflict=stopView(a=>a.stopReadStatus=status)
 assert.equal(conflict.verifiedStops.length,0)
 assert.equal(conflict.risk.alerts.length,1)
}

const liteOnly = change => partial((m,a,s) => { m.unresolvedAlerts=[]; change?.(m,a,s) }).onlyLiteMissing
assert.equal(liteOnly(),true)
for (const change of [
 m=>m.status='ALERT_PARTIAL', m=>m.alerts=[{}], m=>m.unresolvedAlerts=[{}],
 m=>m.checkedCount=0, m=>m.unknownReasons={LITE_OTHER:1}, m=>m.unknownCount++
]) assert.notEqual(liteOnly(change),true)

const m5Branches=['v12-maker108','legacy-runner','legacy-baseline','legacy-excludeUsdStablecoins','v12-algo-120','v12-maker108-extra']
const testAccount=branch=>({branch,role:branch.startsWith('legacy-')?'legacy':'paper',observed_ms:now,equity_usdt:983})
const m5Result=sandbox.parse('v12-winners140',{as_of_ms:now,accounts:m5Branches.filter(b=>!b.startsWith('legacy-')).map(testAccount),legacy:m5Branches.filter(b=>b.startsWith('legacy-')).map(testAccount)})
assert.equal(m5Result.rows.length,6)
assert.equal(m5Result.rows.filter(r=>r.group==='Archiv').length,4)
assert.ok(m5Result.rows.every(r=>r.equity===983))
assert.equal(m5Result.rows.find(r=>r.name==='ALGO 120').group,'V12')
assert.equal(m5Result.rows.find(r=>r.name==='MAKER108 EXTRA').group,'V12')
assert.equal(sandbox.parse('top100-runner-early',{generatedAt:now,portfolio:{liquidationEquityUSDT:990}}).rows[0].group,'Archiv')
console.log('M5 archive routing passed')

const m6Status=(branch,stamp,health,source_status)=>sandbox.parse('v12-winners140',{
 as_of_ms:now,accounts:[{...testAccount(branch),observed_ms:stamp,health,source_status,open:0}],legacy:[]
}).rows[0].operation
assert.equal(m6Status('v12-algo-120',now,'fresh','observing'),'observing')
assert.equal(m6Status('v12-algo-120',now,'stale','observing'),'gap')
assert.equal(m6Status('v12-algo-120',now,'fresh',null),undefined)
assert.equal(m6Status('legacy-baseline',1798672810937,'stale',null),'retired')
assert.notEqual(m6Status('legacy-baseline',1798672810938,'stale',null),'retired')
assert.equal(sandbox.parse('top100-runner-early',{asOf:1798700513894,portfolio:{}}).rows[0].operation,'retired')
console.log('M6 operation and retirement evidence passed')

const m6Demo=status=>JSON.parse(sandbox.decodeReport('cubrik', JSON.stringify({
 account:'demo',asOf:now,agents:[{key:'test',name:'Test',status}]
}))).rows[0]
assert.equal(m6Demo('Aktiv seit gestern').scheduleNote,'active')
assert.equal(m6Demo('Pausiert seit gestern').scheduleNote,'paused')
assert.equal(m6Demo('SOL Short offen').scheduleNote,null)
assert.equal(m6Demo('Aktiv seit gestern').operation,undefined)
const m6Server=status=>sandbox.parse('server',{generatedAt:now,researchOnly:true,executionImpact:false,
 baseline:{lifecycle:{status}}}).rows[0].operation
assert.equal(m6Server('active'),'running')
assert.equal(m6Server('paused'),'paused')
assert.equal(m6Server('unknown'),undefined)
const m6Wld=lag=>sandbox.parse('wld-breakout-forward',{mode:'forward_paper',instrument:'WLD-USDT-SWAP',
 orders_placed:false,rules:{bar_minutes:30},accounts:{a:{position:null}},observed_ms:now,next_ms:now-lag,forward_bars:1}).rows[0]
assert.equal(m6Wld(0).operation,'bars')
assert.equal(m6Wld(1800000).operation,undefined)
assert.equal(m6Wld(-1).operation,undefined)
console.log('M6 distinct sources passed')

import test from 'node:test';
import assert from 'node:assert/strict';
import {mergeLiquidationCheck} from '../pionex-account-read-sync.js';

const first='2026-12-04T10:00:00Z', second='2026-12-04T10:30:00Z';
const third='2026-12-04T11:00:00Z';
const a={kind:'bot',id:'a',distancePct:2}, b={kind:'bot',id:'b',distancePct:8};
const previous={alerts:[a,b],coverageComplete:true,checkedAt:first,attemptAt:first};

test('partial coverage separates unresolved breaches from current alerts and clears verified recoveries',()=>{
  const partial=mergeLiquidationCheck(previous,{
    checkedAt:second,status:'PARTIAL',alerts:[],assessedKeys:['bot:b'],coverageComplete:false
  },second);
  assert.deepEqual(partial.alerts,[]);
  assert.deepEqual(partial.unresolvedAlerts,[{...a,lastObservedAt:first}]);
  assert.equal('assessedKeys' in partial,false);
  const retry=mergeLiquidationCheck(partial,{
    checkedAt:third,status:'UNAVAILABLE',coverageComplete:false,alerts:[]
  },third);
  assert.deepEqual(retry.unresolvedAlerts,partial.unresolvedAlerts);
  assert.equal(mergeLiquidationCheck(retry,previous,first),retry);
});

test('a later complete poll resolves previously unresolved rows including closed bots',()=>{
  const next=mergeLiquidationCheck({...previous,unresolvedAlerts:[a]},{
    checkedAt:second,coverageComplete:true,status:'ALERT',alerts:[b],assessedKeys:['bot:b']
  },second);
  assert.deepEqual(next.unresolvedAlerts,[]);
  assert.deepEqual(next.alerts,[b]);
});

test('account poll uses signed GET positions; a confirmed breach is persisted before notification',async()=>{
  const {runPionexAccountReadOnce}=await import('../pionex-account-read-sync.js');
  const observed=Date.parse(first);
  let state={};
  const calls=[];
  const fetchImpl=async(url,options)=>{
    assert.equal(options.method,'GET');
    calls.push(new URL(url).pathname);
    const data=url.includes('/uapi/v1/account/positions?') ?
      {positions:[{positionId:'p1',symbol:'BTC_USDT_PERP',positionSide:'LONG',
        netSize:'1',markPrice:'100',liquidationPrice:'91'}]} : {balances:[]};
    return {ok:true,text:async()=>JSON.stringify({result:true,timestamp:observed,data})};
  };
  let delivered=false;
  const result=await runPionexAccountReadOnce({
    env:{DATABASE_URL:'fixture',PIONEX_READ_API_KEY:'read',PIONEX_READ_API_SECRET:'fixture'},
    now:()=>observed,fetchImpl,
    updateState:async(_env,mutate)=>{state=mutate(state); return true;},
    notify:async report=>{
      assert.equal(state.pionexLiquidationMonitor.alerts[0].distancePct,9);
      assert.equal(report.alerts[0].kind,'position');
      delivered=true;
    }
  });
  assert.equal(result.ok,true);
  assert.equal(delivered,true);
  assert.ok(calls.includes('/uapi/v1/account/positions'));
  assert.equal(state.pionexLiquidationMonitor.coverageComplete,false);
  assert.equal(state.pionexAccountSync.status,'OK');
});

test('Lite wallet-only poll persists an alert without a grid detail',async()=>{
  const {runPionexAccountReadOnce}=await import('../pionex-account-read-sync.js');
  const observed=Date.parse(first);
  const lite={buOrderType:'futures_lite',buOrderId:'lite',positionSide:'SHORT',
    symbol:'BTC_USDT_PERP',liquidationPrice:'109'};
  let state={},sent;
  const fetchImpl=async(url,options)=>{
    assert.equal(options.method,'GET');
    const path=new URL(url).pathname;
    if(path.endsWith('/futuresGrid/order'))throw Error('unsupported');
    const data=path.endsWith('/positions')?{positions:[]}:
      path.endsWith('/balancesFull')?{botAccount:{detail:[{type:'FUTURES_LITE',
        count:1,hasMore:false,list:[lite]}]}}:
      path.endsWith('/indexes')?{indexes:[{symbol:lite.symbol,updateTime:observed,markPrice:'100'}]}:{balances:[]};
    const body={result:true,timestamp:observed,data};
    return {ok:true,text:async()=>JSON.stringify(body),json:async()=>body};
  };
  const result=await runPionexAccountReadOnce({
    env:{DATABASE_URL:'fixture',PIONEX_READ_API_KEY:'read',PIONEX_READ_API_SECRET:'fixture'},
    now:()=>observed,fetchImpl,
    updateState:async(_env,mutate)=>{state=mutate(state);return true;},
    notify:async report=>{sent=report;}
  });
  assert.equal(result.ok,true);
  assert.equal(state.pionexLiquidationMonitor.status,'ALERT');
  assert.equal(sent.alerts[0].distancePct,9);
  assert.equal(result.liquidationCoverage.lite.checked,1);
});

test('Lite fallback uses complete running list, verifies identity and never prints venue data',async()=>{
  const {fetchPionexReadSnapshot}=await import('../pionex-account-read-sync.js');
  const {assessPionexLiquidation}=await import('../pionex-liquidation-risk.js');
  const observed=Date.parse(first);
  const lite={buOrderType:'futures_lite',buOrderId:'private-id'};
  const risk={positionSide:'LONG',symbol:'BTC_USDT_PERP',liquidationPrice:'92',markPrice:100,markPriceUpdateTime:observed};
  for(const mode of ['valid','duplicate','other','old','nested','wrong-type','truncated','offline','closed']){
    const fetchImpl=async(input,opts)=>{
      assert.equal(opts.method,'GET');
      const url=new URL(input),path=url.pathname;
      let data={},timestamp=observed;
      if(path.endsWith('/positions'))data={positions:[]};
      if(path.endsWith('/balancesFull'))data={botAccount:{detail:[{type:'FUTURES_LITE',
        count:1,hasMore:false,list:[mode==='nested'?{...lite,buOrderData:risk}:lite]}]}};
      if(path.endsWith('/futuresGrid/order'))throw Error('unsupported');
      if(path==='/api/v1/bot/orders'){
        if(mode==='offline'||mode==='nested')throw Error('ignored');
        const order={...lite,buOrderData:risk};
        if(mode==='old')timestamp-=900001;
        if(mode==='other')order.buOrderId='unrelated';
        if(mode==='wrong-type')order.buOrderType='futures_grid';
        if(mode==='closed')order.buOrderData={...risk,status:'finished'};
        data=url.searchParams.has('pageToken')?{results:[order],nextPageToken:mode==='truncated'?'next':null}:
          {results:mode==='duplicate'?[order]:[],nextPageToken:'next'};
      }
      return {ok:true,text:async()=>JSON.stringify({result:true,timestamp,data})};
    };
    const options={apiKey:'test',apiSecret:'test',now:()=>observed,fetchImpl};
    const s=await fetchPionexReadSnapshot(options);
    const r=await assessPionexLiquidation(s,options);
    assert.equal(r.status,['valid','nested'].includes(mode)?'ALERT':'PARTIAL',mode);
    assert.doesNotMatch(JSON.stringify(s.liteSources),/private-id|BTC|92/);
    if(mode==='valid')assert.equal(s.liteSources.matched,1);
  }
});

test('private reference is bound to the confirmed order and investment, expires, never grants coverage',async()=>{
  const {compareMultiReferences,confirmMultiTerms,carryMultiConfirmations}=await import('../pionex-multi-confirmation.js');
  const at=Date.parse(first);
  const position={buOrderType:'futures_lite',buOrderId:'test',investmentToken:'ETH',cateType:'inverse',investmentAmount:2};
  const snapshot={updatedAt:first,walletObservedAt:at,walletStatus:'OK',walletBotRisk:{supportedScope:{identityComplete:true}},
    wallet:{botPaginationComplete:true,botScopeCategoriesVerified:true,botEntries:[position]}};
  const report={checkedAt:first,coverageComplete:false,liteCoverage:{total:1,checked:0}};
  const entry={id:'test',coin:'ETH',side:'LONG',leverage:3,previous:null,reference:{investment:2,price:91,observedAt:at}};
  const state={privateRevision:1,pionexAccount:snapshot,pionexAccountSync:{status:'OK'}};
  const save=reference=>confirmMultiTerms(state,{entries:[{...entry,reference}],snapshotAt:first},at);
  for(const patch of [{price:-1},{investment:1},{observedAt:at+1},{observedAt:at-3600000}])
    assert.equal(save({...entry.reference,...patch}).status,409);
  assert.equal(save(entry.reference).status,200);
  const marks=new Map([['ETH_USDT_PERP',100]]);
  assert.equal(compareMultiReferences(snapshot,report,marks)[0].distancePct,9);
  assert.equal(compareMultiReferences(snapshot,report,new Map())[0].distancePct,null);
  assert.equal(report.coverageComplete,false);
  const other=structuredClone(snapshot);
  other.wallet.botEntries[0].investmentAmount=3;
  delete other.wallet.botEntries[0].manualTerms;
  carryMultiConfirmations(snapshot,other);
  assert.equal(other.wallet.botEntries[0].manualTerms.reference,undefined);
  snapshot.walletObservedAt=Date.parse(third);
  assert.deepEqual(compareMultiReferences(snapshot,{...report,checkedAt:third},marks),[]);
});

test('independent account detail requires explicit Lite linkage and valid current data',async()=>{
  const {fetchPionexReadSnapshot}=await import('../pionex-account-read-sync.js');
  const {assessPionexLiquidation}=await import('../pionex-liquidation-risk.js');
  const at=Date.parse(first);
  for(const mode of ['id','order','unrelated','stale','oldMark','conflict','duplicate','closed','offline']){
    const lite={buOrderType:'futures_lite',buOrderId:'test'};
    const p={positionId:'p1',positionSide:'LONG',netSize:'1',markPrice:100,liquidationPrice:95,symbol:'BTC_USDT_PERP'};
    if(mode==='order')Object.assign(p,lite);
    else if(mode!=='unrelated')lite.positionId=p.positionId;
    if(mode==='conflict')p.buOrderId='different';
    if(mode==='closed')p.netSize=0;
    if(mode==='oldMark')p.markPriceUpdateTime=at-900001;
    const fetchImpl=async(input,opts)=>{
      assert.equal(opts.method,'GET');
      const path=new URL(input).pathname;
      let timestamp=at,data={};
      if(path.endsWith('/positions'))data={positions:[]};
      if(path.endsWith('/balancesFull'))data={botAccount:{detail:[{type:'FUTURES_LITE',
        count:1,hasMore:false,list:[lite]}]}};
      if(path.endsWith('/futuresGrid/order'))throw Error('unsupported');
      if(path==='/uapi/v1/account/detail'){
        if(mode==='offline')throw Error('unavailable');
        if(mode==='stale')timestamp-=900001;
        data={positions:mode==='duplicate'?[p,p]:[p]};
      }
      return {ok:true,text:async()=>JSON.stringify({result:true,timestamp,data})};
    };
    const options={apiKey:'test',apiSecret:'test',now:()=>at,fetchImpl};
    const s=await fetchPionexReadSnapshot(options);
    const r=await assessPionexLiquidation(s,options);
    assert.equal(r.status,['id','order'].includes(mode)?'ALERT':'PARTIAL',mode);
    if(r.status==='ALERT')assert.equal(r.alerts[0].distancePct,5);
    assert.doesNotMatch(JSON.stringify(s.liteSources),/p1|BTC|private-id/);
  }
});

import {mergePionexAccountState,normalizeWalletBotEntries} from '../pionex-account-read-sync.js';
function litePoll(state,n,fields={},complete=true,assessedKeys=[]){
  const at=Date.parse(first)+60000*n, iso=new Date(at).toISOString();
  const list=fields===null?[]:[{buOrderType:'futures_lite',buOrderId:'X',cateType:'inverse',
    investmentAmount:'2',investmentToken:'BTC',dynamicMarginToken:'BTC',...fields}];
  return mergePionexAccountState(state,{attemptAt:iso,status:'OK',snapshot:{updatedAt:iso,walletObservedAt:at,
    walletStatus:'OK',walletBotRisk:{supportedScope:{identityComplete:true}},
    wallet:{prices:{BTC:{priceInUsd:fields?.px??null}},botPaginationComplete:complete,botScopeCategoriesVerified:true,
      botEntries:normalizeWalletBotEntries([{type:'TRADING_BOT',list}])}},
    liquidationMonitor:{checkedAt:iso,status:'PARTIAL',alerts:[],assessedKeys,coverageComplete:false}});
}

test('margin deltas invalidate references even with unchanged investment and survive wallet outages',()=>{
  let state=litePoll({},0,{dynamicMargin:'1'});
  assert.equal(state.pionexLiquidationMonitor.liteChange,undefined);
  state.pionexAccount.wallet.botEntries[0].manualTerms={side:'LONG',reference:{investment:2}};
  state=litePoll(state,1,null,false);
  state=litePoll(state,2,{dynamicMargin:'0.8',dynamicMarginToken:'ETH'});
  assert.equal(state.pionexLiquidationMonitor.liteTracking.explicit,0);
  state=litePoll(state,3,{dynamicMargin:'0.5'});
  assert.equal(state.pionexLiquidationMonitor.liteChange.kind,'margin');
  assert.equal(state.pionexMultiNotes[0].manualTerms.reference,undefined);
  const retry=litePoll(state,4,{dynamicMargin:'0.50'});
  assert.deepEqual(retry.pionexLiquidationMonitor.liteChange,state.pionexLiquidationMonitor.liteChange);
  assert.equal(litePoll(retry,19,{dynamicMargin:0.5}).pionexLiquidationMonitor.liteChange,undefined);
  assert.equal(litePoll(retry,5,{dynamicMargin:1}).pionexMultiNotes[0].manualTerms.reference,undefined);
});

test('investment change is distinct, closure retires samples and verified coverage suppresses gap notices',()=>{
  const base=litePoll({},0), changed=litePoll(base,1,{investmentAmount:3});
  assert.equal(changed.pionexLiquidationMonitor.liteChange.kind,'investment');
  assert.deepEqual(litePoll(changed,0),changed);
  assert.equal(litePoll(changed,2,{},true,['linkedLite:X']).pionexLiquidationMonitor.liteChange,undefined);
  assert.equal(litePoll(changed,2,{buOrderId:'Y'}).pionexLiquidationMonitor.liteChange,undefined);
  assert.equal(litePoll(litePoll(changed,2,null),3).pionexLiquidationMonitor.liteChange,undefined);
});

test('older references cannot be restored after margin moves or conflicts',async()=>{
  const {confirmMultiTerms,carryMultiConfirmations}=await import('../pionex-multi-confirmation.js');
  const state=litePoll(litePoll({},0,{dynamicMargin:1}),1,{dynamicMargin:2});
  const time=Date.parse(first)+120000;
  state.pionexAccount.updatedAt=new Date(time).toISOString();
  const entry={id:'X',coin:'BTC',side:'LONG',leverage:2,previous:null,
    reference:{price:100,investment:2,observedAt:Date.parse(first)}};
  assert.equal(confirmMultiTerms(state,{entries:[entry],snapshotAt:first},time).status,409);
  const old=state.pionexAccount;
  old.wallet.botEntries[0].manualTerms={side:'LONG',reference:{investment:2}};
  const next=litePoll({},2,{dynamicMargin:2}).pionexAccount;
  next.wallet.botEntries[0].liteConflict=true;
  carryMultiConfirmations(old,next);
  assert.equal(next.wallet.botEntries[0].manualTerms.reference,undefined);
});

test('inverse stress is independent from exchange coverage and restarts on a margin change',()=>{
  function run(sign,amount,extra={}){
    let state={};
    for(const [i,px] of [100,102,99,100].entries()){
      state=litePoll(state,i,{px,profitToken:'BTC',profit:sign*1000*(1/100-1/px),
        investmentAmount:amount,dynamicMargin:1,...extra});
    }
    return state;
  }
  const state=run(1,1),monitor=state.pionexLiquidationMonitor;
  assert.deepEqual(monitor.liteStress.warnings,['X']);
  assert.deepEqual(monitor.alerts,[]);
  assert.equal(monitor.coverageComplete,false);
  assert.deepEqual(run(-1,1).pionexLiquidationMonitor.liteStress.warnings,[]);
  assert.deepEqual(run(-1,0.8).pionexLiquidationMonitor.liteStress.warnings,['X']);
  const assumed=run(1,1,{profitToken:null}).pionexLiquidationMonitor;
  assert.deepEqual(assumed.liteStress.assumed,['X']);
  assert.deepEqual(assumed.liteStress.warnings,['X']);
  assert.equal(assumed.coverageComplete,false);
  assert.deepEqual(run(1,0.001,{profitToken:null}).pionexLiquidationMonitor.liteStress.tested,[]);
  for(const extra of [{profitToken:'USD'},{profitToken:null,cateType:'linear'},{profitToken:null,buOrderData:{profitToken:'USDT'}},{positionSide:'SHORT'},{status:'closed'},{buOrderData:{positionSide:'SHORT'}}])
    assert.deepEqual(run(1,1,extra).pionexLiquidationMonitor.liteStress.tested,[]);
  const next=litePoll(state,4,{px:101,investmentAmount:1,dynamicMargin:2,profitToken:'BTC',profit:0});
  assert.deepEqual(next.pionexLiquidationMonitor.liteStress.reset,['X']);
  assert.equal(next.pionexLiquidationMonitor.liteTracking.stressSamples,0);
  assert.deepEqual(next.pionexLiquidationMonitor.liteStress.tested,[]);
});

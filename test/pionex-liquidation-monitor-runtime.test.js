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

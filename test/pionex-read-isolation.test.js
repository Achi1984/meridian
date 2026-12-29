import test from 'node:test';
import assert from 'node:assert/strict';
import {runPionexAccountReadOnce,mergePionexAccountState} from '../pionex-account-read-sync.js';
import {pionexReadNotice,monitorForSnapshot,liquidationNotice} from '../v11/pionex-liquidation-warning.js';
const now=Date.parse('2026-12-29T11:27:39Z'),last=new Date(now-86400000).toISOString();
async function exercise({expired=false,stamp=now,total='123.45'}={}){
  let state={pionexAccount:{updatedAt:last},pionexAccountSync:{lastSuccessAt:last}};
  const result=await runPionexAccountReadOnce({
    env:{DATABASE_URL:'fixture',PIONEX_API_KEY:'mock',PIONEX_API_SECRET:'mock'},
    now:()=>now,updateState:async(_,merge)=>{state=merge(state);return true},notify:async()=>{},
    fetchImpl:async(url,opt)=>{
      assert.equal(opt.method,'GET');
      return Response.json(expired||new URL(url).pathname.endsWith('/positions')?
        {result:false,code:'APIKEY_EXPIRED',message:'private-detail'}:
        {result:true,timestamp:stamp,data:{totalInUsdt:total}});
    }
  });
  assert.equal(result.ok,false);
  assert.equal(state.pionexAccount.updatedAt,last);
  assert.equal(state.pionexAccountSync.lastSuccessAt,last);
  assert.equal(state.pionexLiquidationMonitor.coverageComplete,false);
  assert.doesNotMatch(JSON.stringify({state,result}),/private-detail/);
  assert.doesNotMatch(JSON.stringify(result),/123.45/);
  return state.pionexAccountSync;
}
test('isolated wallet expires independently',async()=>{
  const sync=await exercise();
  assert.equal(sync.walletObservation.totalInUsdt,123.45);
  assert.equal(sync.readStatus.positions,'pionex_read_api_APIKEY_EXPIRED');
  assert.match(pionexReadNotice(sync,now).text,/123,45 USDT/);
  assert.doesNotMatch(pionexReadNotice(sync,now+900000).text,/USDT/);
  assert.equal(pionexReadNotice(null,now).text,'');
});
test('all endpoints expired, no wallet fallback',async()=>{
  const sync=await exercise({expired:true});
  assert.equal(sync.walletObservation,undefined);
  assert.equal(pionexReadNotice(sync,now).text.match(/Schlüssel abgelaufen/g).length,4);
});
test('invalid wallet observations never displayed',async()=>{
  for(const opts of [{stamp:now+1},{stamp:now-950000},{stamp:null},{total:-1},{total:''}]){
    const sync=await exercise(opts);
    assert.equal(sync.walletObservation,undefined);
    assert.doesNotMatch(pionexReadNotice(sync,now).text,/USDT/);
  }
});
test('late failing replica cannot undo newer successful sync',()=>{
  const state={pionexAccountSync:{status:'OK',lastAttemptAt:new Date(now).toISOString()}};
  assert.deepEqual(mergePionexAccountState(state,{attemptAt:last,status:'ERROR'}),state);
});

test('dashboard explains missing Lite lists only for a matching fresh partial check',()=>{
  const at=new Date(now).toISOString();
  const data={pionexAccountSync:{status:'OK',lastAttemptAt:at,lastSuccessAt:at},
    pionexAccount:{liteSources:{contracts:0,list:'NULL_RESULTS',accountDetail:'NULL_POSITIONS'}},
    pionexLiquidationMonitor:{status:'PARTIAL',attemptAt:at,checkedAt:at,alerts:[],thresholdPct:10,
      coverageComplete:false,checkedCount:11,unknownCount:1,unknownReasons:{LITE_SYMBOL:1}}};
  const notice=t=>liquidationNotice(monitorForSnapshot(data),t);
  assert.match(notice(now).detail,/direkt in Pionex prüfen/);
  assert.match(notice(now).title,/unvollständig/);
  assert.doesNotMatch(notice(now+1800000).detail,/Bot-Liste/);
  data.pionexAccountSync.lastSuccessAt=last;
  assert.doesNotMatch(notice(now).detail,/Bot-Liste/);
  data.pionexAccountSync.lastSuccessAt=at;
  data.pionexAccount.liteSources.list='COMPLETE';
  assert.doesNotMatch(notice(now).detail,/Bot-Liste/);
});

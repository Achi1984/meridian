import test from 'node:test';
import assert from 'node:assert/strict';
import {readPositionStops} from '../pionex-stop-evidence.js';
const t=1800000000000;
const row={positionId:'p1',source:'PIONEX_FUTURES_READ_API',symbol:'TEST_USDT',side:'SHORT',
  positionSide:'BOTH',netSize:-2,avgPrice:103,markPrice:99};
const order={triggerFunction:'POSITION',triggerId:'t1',triggerPositionId:'p1',symbol:row.symbol,
  state:'SUBMITTED',triggerPrice:'101.5',triggerPriceType:'MARKPRICE',type:'CLOSE',size:'',
  triggerType:'GREATER_EQUAL',side:'BUY',positionSide:'BOTH'};
async function check({rows=[{...row}],orders=[order],stamp=t,cursor='',fail=false}={}){
  let called=false;
  const status=await readPositionStops(rows,t,{now:()=>t,apiKey:'sample',apiSecret:'sample',
    fetchImpl:async(url,options)=>{
      const u=new URL(url);
      called=options.method==='GET'&&u.pathname==='/uapi/v1/trade/allTriggers'&&
        u.searchParams.get('state')==='SUBMITTED'&&u.searchParams.get('triggerFunction')==='POSITION';
      if(fail)throw Error('offline');
      return new Response(JSON.stringify({result:true,timestamp:stamp,data:{triggers:orders,nextPageCursor:cursor}}));
    }});
  assert.equal(called,true);
  return {status,rows};
}
test('short SL distinct from take profit, no private identifiers',async()=>{
  const {rows,status}=await check({orders:[order,{...order,triggerId:'t2',triggerType:'LESS_EQUAL',triggerPrice:'88'}]});
  assert.equal(status,'MATCHED');
  assert.deepEqual(rows[0].stopEvidence,{source:'PIONEX_POSITION_CLOSE_V1',symbol:row.symbol,side:'SHORT',stop:101.5,basis:'MARKPRICE',observed:t});
});
test('long, last price',async()=>{
  const r=await check({rows:[{...row,side:'LONG',netSize:2}],orders:[{...order,side:'SELL',triggerType:'LESS_EQUAL',triggerPriceType:'LASTPRICE',triggerPrice:'98'}]});
  assert.equal(r.rows[0].stopEvidence.stop,98);
});
for(const patch of [{symbol:'OTHER'},{triggerPositionId:'p2'},{positionSide:'LONG'},{triggerFunction:'NORMAL'},
  {state:'CANCELED'},{orderId:1},{side:'SELL'},{triggerType:'LESS_EQUAL'},{type:'LIMIT'},{size:'1'},
  {triggerPrice:'0'},{triggerPrice:'NaN'},{triggerPrice:'98'},{triggerPriceType:'unknown'}]){
  test('reject '+JSON.stringify(patch),async()=>assert.equal((await check({orders:[{...order,...patch}]})).rows[0].stopEvidence,undefined));
}
test('missing, ambiguous or stale feed never annotates a position',async()=>{
  for(const args of [{orders:[]},{orders:[order,order]},{orders:[order,{...order,triggerId:'t3'}]},
    {cursor:'more'},{fail:true},{stamp:t+1},{stamp:t-90000},{rows:[{...row},{...row}]},{rows:[{...row,netSize:0}]}]){
    const {rows}=await check(args);
    assert.ok(rows.every(x=>!x.stopEvidence));
  }
});
test('Lite without a usable position can only report API availability',async()=>{
  for(const [opts,expected] of [[{},'TRIGGERS_WITHOUT_POSITION'],[{orders:[]},'NO_ACTIVE_TRIGGERS'],[{fail:true},'UNAVAILABLE']]){
    const result=await check({rows:[],...opts});
    assert.deepEqual(result,{rows:[],status:expected});
  }
});

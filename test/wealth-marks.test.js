import {test} from 'node:test';
import assert from 'node:assert/strict';
import {wealthMark,recordWealth,readWealth} from '../wealth-marks.js';
const at=Date.UTC(2026,1,1),fx={at,rate:0.98},prices={BTC:20};
function data(){
 return {pionexAccountSync:{status:'OK'},pionexAccount:{walletStatus:'OK',wallet:{totalInUsdt:50},walletObservedAt:at},
 portfolio:{manualVenueBalances:[{venue:'OKX',valueUsd:4,updatedAt:at,source:'OKX_READ_API_ASSET_VALUATION'}],
 ledgerManualSnapshot:{source:'USER_MANUAL_SNAPSHOT',observedAt:new Date(at-90000000).toISOString(),
 holdings:[{symbol:'BTC',quantity:'2'},{symbol:'USDT',quantity:'10'}]}}};
}
test('manual inventory marked in USD with no authority mutation or private quantities in result',()=>{
 const d=data(),p=wealthMark(d,prices,fx,at);
 assert.deepEqual(p,{at,ledger:49,pionex:49,okx:4,ledgerAt:at-90000000,fxAt:at,walletAt:at,okxAt:at});
 assert.deepEqual(d,data());
});
test('no partial marks or assumed parity',()=>{
 for(const change of [
  d=>d.pionexAccount.walletObservedAt=at-900000,d=>d.pionexAccount.walletObservedAt=at+1,
  d=>d.pionexAccount.wallet.totalInUsdt=null,d=>d.pionexAccountSync.status='FAILED',
  d=>d.portfolio.manualVenueBalances[0].updatedAt=at-86400000,
  d=>d.portfolio.manualVenueBalances.push(d.portfolio.manualVenueBalances[0]),
  d=>d.portfolio.ledgerManualSnapshot.holdings[0].quantity='-1']){
  const d=data();change(d);assert.equal(wealthMark(d,prices,fx,at),null);
 }
 assert.equal(wealthMark(data(),{},fx,at),null);
 assert.equal(wealthMark(data(),prices,{rate:1,at:at-180000},at),null);
});
test('server round trip with fallback quote, bounded retention, old rows filtered',async()=>{
 const calls=[],db={query:async(sql,args)=>{calls.push([sql,args]);return {rows:[]}}};
 const get=async url=>{
   if(url.includes('coinbase'))throw Error();
   return {error:[],result:{USDTZUSD:[['0.98','1',at/1000]]}};
 };
 assert.equal(await recordWealth(db,data(),prices,get,()=>at),'OK');
 assert.match(calls[1][0],/ON CONFLICT/);
 assert.equal(calls[1][1][0]-calls[2][1][0],31*288);
 const mark=JSON.parse(calls[1][1][1]);
 for(const days of [7,30]){
   const archive=await readWealth({query:async(sql,args)=>{
    assert.equal(args[2],days===7?1:4);
    assert.ok((args[1]-args[0])/args[2]+1<=2200);
    return {rows:[{mark},{mark:{...mark,fxAt:at-180000}}]};
   }},days*86400000,at);
   assert.deepEqual(archive.points,[mark]);
 }
});
test('Pionex epoch times match the native reader',()=>{
 for(const stamp of [String(at),String(at/1000),at/1000,new Date(at).toISOString()]){
   const d=data();d.pionexAccount.walletObservedAt=stamp;
   assert.equal(wealthMark(d,prices,fx,at).walletAt,at);
 }
});

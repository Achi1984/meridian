import test from 'node:test';
import assert from 'node:assert/strict';
import {commandHistory,commandObservation} from '../command-history.js';

test('archive captures full USD valuation and rejects missing legs and stale FX',()=>{
  const now=Date.now(),stamp=new Date(now).toISOString();
  const portfolio={ledgerManualSnapshot:{source:'USER_MANUAL_SNAPSHOT',observedAt:stamp,holdings:[{symbol:'BTC',quantity:'1'}]},
    manualVenueBalances:[{venue:'OKX',source:'OKX_READ_API_ASSET_VALUATION',valueUsd:0,updatedAt:stamp}]};
  const data={portfolio,pionexAccountSync:{status:'OK'},pionexAccount:{walletStatus:'OK',updatedAt:stamp,wallet:{totalInUsdt:100}}};
  const ticks=[{symbol:'BTCUSDT',price:'200'}];
  const fx={price:'0.99',time:stamp};
  assert.equal(commandObservation(data,ticks,fx,now).total,297);
  assert.equal(commandObservation(data,[],fx,now),null);
  assert.equal(commandObservation(data,ticks,{...fx,time:new Date(now-180000).toISOString()},now),null);
  portfolio.manualVenueBalances=[];
  assert.equal(commandObservation(data,ticks,fx,now),null);
});


test('capture retries an incomplete slot and skips a completed slot',async t=>{
  const now=1800000010000;
  t.mock.method(Date,'now',()=>now);
  const stamp=new Date(now).toISOString();
  const data={portfolio:{ledgerManualSnapshot:{source:'USER_MANUAL_SNAPSHOT',observedAt:stamp,holdings:[{symbol:'BTC',quantity:'1'}]},
    manualVenueBalances:[{venue:'OKX',source:'OKX_READ_API_ASSET_VALUATION',valueUsd:0,updatedAt:stamp}]},
    pionexAccountSync:{status:'OK'},pionexAccount:{walletStatus:'OK',updatedAt:stamp,wallet:{totalInUsdt:100}}};
  let healthy=false,loads=0;
  t.mock.method(globalThis,'fetch',async url=>({ok:healthy,json:async()=>url.includes('coinbase')?
    {price:'1',time:stamp}:[{symbol:'BTCUSDT',price:'200'}]}));
  const attempts=[];
  const archive=commandHistory({query:async(sql,args)=>{
    if(sql.startsWith('INSERT'))attempts.push(args);
  }},async()=>{loads++;return data;});
  await archive.capture();
  healthy=true;
  await archive.capture();
  await archive.capture();
  assert.equal(loads,2);
  assert.equal(attempts.length,2);
  assert.equal(attempts[0][0],attempts[1][0]);
  assert.equal(attempts[0][2],null);
  assert.equal(JSON.parse(attempts[1][2]).total,300);
});

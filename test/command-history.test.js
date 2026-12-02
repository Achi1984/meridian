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
    {price:'1',time:stamp}:[{symbol:'BTCUSDT',price:'200'},null,{symbol:'DOGEUSDT',price:'1'},{symbol:'DOGEUSDT',price:'2'}]}));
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
  assert.deepEqual(JSON.parse(attempts[0][2]),{causes:['MARKET_DATA_UNAVAILABLE']});
  assert.equal(JSON.parse(attempts[1][2]).total,300);
});

test('capture records a stale FX cause without persisting component values',async t=>{
  const now=1800000010000;
  t.mock.method(Date,'now',()=>now);
  const stamp=new Date(now).toISOString();
  const data={portfolio:{ledgerManualSnapshot:{source:'USER_MANUAL_SNAPSHOT',observedAt:stamp,holdings:[{symbol:'BTC',quantity:'1'}]},
    manualVenueBalances:[{venue:'OKX',source:'OKX_READ_API_ASSET_VALUATION',valueUsd:99,updatedAt:stamp}]},
    pionexAccountSync:{status:'OK'},pionexAccount:{walletStatus:'OK',updatedAt:stamp,wallet:{totalInUsdt:100}}};
  t.mock.method(globalThis,'fetch',async url=>({ok:true,json:async()=>url.includes('coinbase')?
    {price:'1',time:new Date(now-180000).toISOString()}:[{symbol:'BTCUSDT',price:'200'}]}));
  let inserted;
  const archive=commandHistory({query:async(sql,args)=>{
    if(sql.startsWith('INSERT'))inserted=args[2];
  }},async()=>data);
  await archive.capture();
  assert.deepEqual(JSON.parse(inserted),{causes:['FX_STALE']});
});

test('capture records a fixed cause for a missing component',async t=>{
  const now=1800000010000;
  t.mock.method(Date,'now',()=>now);
  const stamp=new Date(now).toISOString();
  const data={portfolio:{ledgerManualSnapshot:{source:'USER_MANUAL_SNAPSHOT',observedAt:stamp,holdings:[{symbol:'BTC',quantity:'1'}]}},
    pionexAccountSync:{status:'OK'},pionexAccount:{walletStatus:'OK',updatedAt:stamp,wallet:{totalInUsdt:100}}};
  t.mock.method(globalThis,'fetch',async url=>({ok:true,json:async()=>url.includes('coinbase')?
    {price:'1',time:stamp}:[{symbol:'BTCUSDT',price:'200'}]}));
  let inserted;
  const archive=commandHistory({query:async(sql,args)=>{
    if(sql.startsWith('INSERT'))inserted=args[2];
  }},async()=>data);
  await archive.capture();
  assert.deepEqual(JSON.parse(inserted),{causes:['OKX_INCOMPLETE']});
});

test('read keeps legacy causes unknown and does not synthesize absent slots',async()=>{
  const rows=[
    {at_ms:'1000',total:null,causes:null},
    {at_ms:'601000',total:'125',causes:null},
    {at_ms:'901000',total:null,causes:['FX_STALE','PRIVATE_VALUE']}
  ];
  const archive=commandHistory({query:async sql=>sql.startsWith('SELECT')?{rows}:{rows:[]}},async()=>({}));
  const result=await archive.read();
  assert.equal(result.private,true);
  assert.deepEqual(result.points,[[1000,null,null],[601000,125,null],[901000,null,['FX_STALE']]]);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {commandObservation} from '../command-history.js';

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

import assert from 'node:assert/strict';
import test from 'node:test';
import {compoundFundingLabel} from '../v11/okx-overview.js';

const hour=Date.UTC(2026,0,1);
const trade=(unverifiedFundingHours,compound=0)=>({
  unverifiedFundingHours,
  net:{compound},
  funding:{compound:0,fixed:0}
});

test('BTC Compounder funding label reports provisional PnL and distinct unresolved UTC hours',()=>{
  assert.equal(compoundFundingLabel([
    trade([hour,hour+3600000],1.25),
    trade([hour+3600000,hour+7200000],-0.5)
  ],2),'Vorläufiger PnL +0,75 USDT · 2 betroffene Trades · 3 UTC-Stunden');
});

test('BTC Compounder funding label shows verified empty coverage as zero',()=>{
  assert.equal(compoundFundingLabel([trade([]),trade([])],2),
    'Funding-Abdeckung vollständig · 0 betroffene Trades · 0 UTC-Stunden');
});

test('BTC Compounder funding labels keep Long and Short coverage separate',()=>{
  assert.equal(compoundFundingLabel([trade([hour,hour+3600000])],1),
    'Vorläufiger PnL 0,00 USDT · 1 betroffener Trade · 2 UTC-Stunden');
  assert.equal(compoundFundingLabel([trade(Array.from({length:5},(_,index)=>hour+index*3600000))],1),
    'Vorläufiger PnL 0,00 USDT · 1 betroffener Trade · 5 UTC-Stunden');
});

test('BTC Compounder funding label keeps missing and truncated journals unknown',()=>{
  for(const trades of [undefined,null,[],[trade(undefined)],[trade([hour]),trade(undefined)]]){
    assert.equal(compoundFundingLabel(trades,1),'Funding-Abdeckung unbekannt');
  }
});

test('BTC Compounder funding label reports known gaps but unknown provisional PnL if journal net is missing',()=>{
  assert.equal(compoundFundingLabel([{unverifiedFundingHours:[hour],funding:{compound:0,fixed:0}}],1),
    'Vorläufiger PnL unbekannt · 1 betroffener Trade · 1 UTC-Stunden');
});

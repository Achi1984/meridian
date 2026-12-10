import {test} from 'node:test';
import assert from 'node:assert/strict';
import {walletSnapshot} from '../v11/whale-copy-dashboard.js';

test('wallet tile distinguishes confirmed zero, stale observations and incomplete accounts',()=>{
  const now=2000000;
  const account={equity:1000,realizedNet:0,openNet:0,open:0,closed:0,missingFunding:0};
  const state={version:1,checkedAt:now,discovery:{panel:['w']},receiptFile:'123-retry.json',
    summary:{direct:account,trend:account}};
  const receipt={observedAt:now,observations:{w:{}},quote:{at:now},seedSampled:true,errors:[]};
  assert.equal(walletSnapshot(state,receipt,now).status,'Aktuell');
  assert.match(walletSnapshot(state,receipt,now+16*60000).status,/veraltet/);
  assert.match(walletSnapshot(state,{...receipt,quote:null},now).status,/Datenlücke/);
  assert.throws(()=>walletSnapshot(state,{...receipt,observedAt:now-1},now));
  account.realizedNet=null;
  assert.throws(()=>walletSnapshot(state,receipt,now));
});

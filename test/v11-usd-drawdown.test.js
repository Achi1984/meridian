import test from 'node:test';
import assert from 'node:assert/strict';
import {commandTotalUsd} from '../v11/depot-read-bootstrap.js';
import {capitalReview} from '../v11/okx-overview.js';

test('Command converts each USDT valuation once at the observed rate',()=>{
  const p={value:100,currency:'USDT',until:200};
  const l={value:50,currency:'USDT',until:200};
  const o={value:20,until:200};
  const q={price:0.98,until:180};
  assert.equal(commandTotalUsd(p,l,o,q,100),167);
  assert.equal(commandTotalUsd({...p,currency:'USD'},l,o,q,100),169);
  assert.equal(commandTotalUsd({...p,currency:null},l,o,q,100),null);
  assert.equal(commandTotalUsd(p,l,o,null,100),null);
  assert.equal(commandTotalUsd(p,l,o,q,180),null);
  assert.equal(commandTotalUsd(p,l,{...o,until:90},q,100),null);
});

test('paper capital review triggers at the ten percent boundary',()=>{
  assert.equal(capitalReview(.09999),'');
  assert.match(capitalReview(1-1080/1200),/gesperrt/);
  assert.match(capitalReview(.11),/gesperrt/);
  assert.match(capitalReview(null),/ungeprüft/);
});

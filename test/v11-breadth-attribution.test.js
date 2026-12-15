import test from 'node:test';
import assert from 'node:assert/strict';
import {breadthEntryComparison} from '../v11/spot-discovery.js';

test('breadth attribution matches original fills by event, asset and time', () => {
  const row = {status:'paper_entry', asset:'btc', detectedAt:1};
  const skipped = reason => ({...row,status:'skipped',reason});
  const accounts = {original:{decisions:{a:row,b:row,c:skipped('unverified_okx_usdt_market'),d:row}},
    noUsdPegsAndBreadth:{decisions:{a:skipped('no_majority'),b:skipped('insufficient_coverage'),
      c:skipped('no_majority'),d:skipped('usd_peg')}}};
  assert.deepEqual(breadthEntryComparison(accounts),{entries:3,rejected:1,missing:1});
  accounts.noUsdPegsAndBreadth.decisions.a.detectedAt = 2;
  assert.equal(breadthEntryComparison(accounts),null);
  assert.equal(breadthEntryComparison({}),null);
});

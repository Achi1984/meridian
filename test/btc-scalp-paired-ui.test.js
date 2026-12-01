import assert from 'node:assert/strict';
import test from 'node:test';
import {scalpPairSummary} from '../v11/okx-overview.js';

test('scalper compares modeled exits for identical entries before funding',()=>{
  const report={paired_count:23,paired_net_usdt:{10:-7.2493,20:-6.1096},
    difference_20_minus_10_usdt:1.1397,coverage:{status:'complete'}};
  assert.equal(scalpPairSummary(report),'23 gemeinsame Positionen · 10 min -7,25 USDT · 20 min -6,11 USDT · Differenz (20 − 10 min) +1,14 USDT · modelliert vor Funding');
  report.coverage.status='ambiguous_truncated_journal';
  assert.match(scalpPairSummary(report),/Journalabdeckung unvollständig/);
});
test('absent comparisons, zero pairs and missing amounts have distinct labels',()=>{
  assert.equal(scalpPairSummary(undefined),null);
  assert.equal(scalpPairSummary({paired_count:0,coverage:{status:'complete'}}),'Noch keine gemeinsam geschlossenen Einstiege');
  assert.match(scalpPairSummary({paired_count:0,coverage:{status:'ambiguous_truncated_journal'}}),/Abdeckung unklar/);
  assert.match(scalpPairSummary({paired_count:1,paired_net_usdt:{10:null,20:0}}),/Daten unvollständig/);
});

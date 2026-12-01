import assert from 'node:assert/strict';
import test from 'node:test';
import {scalpPairSummary,scalpRows} from '../v11/okx-overview.js';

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

test('scalper card renders the published pair inside timeout details and retains legacy aggregate rows',t=>{
  class Element {
    dataset={};
    children=[];
    style={};
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const report={balance:997,closed:7,minutes:120,
    timeoutComparison:{arms:{10:{balance:999,closed:2},20:{balance:998,closed:3}}}};
  const details=()=>scalpRows(report).find(node=>node.dataset.comparison==='scalp');
  const before=details().children.map(node=>node.textContent);
  assert.equal(before.length,2);
  assert.match(before[1],/10 min: -1,00 USDT.*20 min: -2,00 USDT/);
  report.timeoutComparison.paired={
    paired_count:1,paired_net_usdt:{10:-0.8,20:0.2},
    difference_20_minus_10_usdt:1,coverage:{status:'complete'}
  };
  const after=details().children.map(node=>node.textContent);
  assert.deepEqual(after.slice(0,2),before);
  assert.match(after[2],/1 gemeinsame Position · 10 min -0,80 USDT · 20 min \+0,20 USDT .*\+1,00 USDT · modelliert vor Funding/);
});

import assert from 'node:assert/strict';
import test from 'node:test';
import {carryRows} from '../v11/okx-overview.js';

class Element{
  children=[];
  dataset={};
  style={};
  append(...items){this.children.push(...items);}
  set textContent(value){this._text=value;}
  get textContent(){return (this._text||'')+this.children.map(child=>child.textContent).join('');}
}

const frozen={
  phase:'running',
  accounts:{
    always:{equity:998.3226114798064,pnl:-1.677388520193631,funding:0.05051708780622556,
      basis:-0.06995999999999039,costs:0.8330640119999999,exitReserve:0.8248815959999999,
      quantity:0.0066,settlementsHeld:4,cashBenchmark:1000,holdBenchmark:987.5419912496295},
    filtered:{equity:1000,pnl:0,funding:0,basis:0,costs:0,exitReserve:0,quantity:0,
      settlementsHeld:0,cashBenchmark:1000,holdBenchmark:987.5419912496295}
  }
};

function render(t,report,previous){
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  return carryRows(report,previous);
}

test('carry card breaks down frozen arms and compares both benchmarks',t=>{
  const rows=render(t,frozen,{querySelector:()=>({open:true})});
  const [always,cashVariants]=rows;
  assert.equal(always.children[1].textContent,'PnL -1,677389 USDT');
  assert.match(always.children[3].textContent,/Funding \+0,050517 USDT · Basis -0,06996 USDT · angefallene Modellkosten 0,833064 USDT · geschätzte Liquidationskosten auf offenen Beinen 0,824882 USDT/);
  assert.match(always.children[3].textContent,/Abgleich .* -1,677389 USDT · berichteter PnL -1,677389 USDT · Abgleich vollständig/);
  assert.match(always.children[4].textContent,/Cash-Benchmark -1,677389 USDT · zum BTC-Halten \+10,78062 USDT/);
  assert.equal(cashVariants.className,'okx-comparison carry-cash');
  assert.equal(cashVariants.open,true);
  assert.match(cashVariants.children[0].textContent,/Varianten ohne Position/);
  assert.match(cashVariants.children[1].children[3].textContent,/Abgleich vollständig/);
});

test('zero-valued accounting fields reconcile and remain complete',t=>{
  const account={equity:1000,pnl:0,funding:0,basis:0,costs:0,exitReserve:0,
    quantity:0,settlementsHeld:0,cashBenchmark:1000,holdBenchmark:1000};
  const [row]=render(t,{phase:'running',accounts:{always:account,filtered:account}});
  assert.equal(row.children[1].textContent,'PnL 0 USDT');
  assert.match(row.children[3].textContent,/Funding 0 USDT · Basis 0 USDT · angefallene Modellkosten 0 USDT · geschätzte Liquidationskosten auf offenen Beinen 0 USDT/);
  assert.match(row.children[3].textContent,/Abgleich vollständig/);
  assert.match(row.children[4].textContent,/Cash-Benchmark 0 USDT · zum BTC-Halten 0 USDT/);
});

test('legacy reports with a missing component are shown as incomplete',t=>{
  const accounts=structuredClone(frozen.accounts);
  delete accounts.always.exitReserve;
  const [row]=render(t,{phase:'running',accounts});
  assert.equal(row.children[1].textContent,'PnL -1,677389 USDT');
  assert.match(row.children[3].textContent,/Liquidationskosten auf offenen Beinen nicht verfügbar/);
  assert.match(row.children[3].textContent,/Abdeckung unvollständig · Werte fehlen/);
});

test('contradictory component totals do not replace reported PnL',t=>{
  const accounts=structuredClone(frozen.accounts);
  accounts.always.pnl=2;
  const [row]=render(t,{phase:'running',accounts});
  assert.equal(row.children[1].textContent,'PnL +2 USDT');
  assert.match(row.children[3].textContent,/berichteter PnL \+2 USDT · Abdeckung unvollständig · Modellabgleich widersprüchlich/);
});

test('cash benchmark identity gates unsupported benchmark comparisons',t=>{
  const account={equity:1010,pnl:-1,funding:0,basis:0,costs:1,exitReserve:0,
    quantity:0,settlementsHeld:0,cashBenchmark:1000,holdBenchmark:1000};
  const [row]=render(t,{phase:'running',accounts:{always:account,filtered:account}});
  assert.equal(row.children[1].textContent,'PnL -1 USDT');
  assert.match(row.children[3].textContent,/Abgleich .* -1 USDT · berichteter PnL -1 USDT/);
  assert.match(row.children[3].textContent,/Kontowert\/Cash\/PnL widersprüchlich/);
  assert.match(row.children[4].textContent,/Benchmarkvergleich nicht verfügbar/);
  assert.doesNotMatch(row.children[4].textContent,/Cash-Benchmark \+10 USDT|BTC-Halten \+10 USDT/);
});

test('planned reports always show incomplete coverage',t=>{
  const accounts=structuredClone(frozen.accounts);
  const rows=render(t,{phase:'planned',accounts});
  assert.equal(rows.length,2);
  for(const row of rows){
    assert.equal(row.children[1].textContent,'PnL nicht verfügbar');
    assert.match(row.children[2].textContent,/Positionsstatus unbekannt · Konto nicht verfügbar · unbekannt Funding-Abrechnungen/);
    assert.match(row.children[3].textContent,/Abdeckung unvollständig · geplant/);
  }
});

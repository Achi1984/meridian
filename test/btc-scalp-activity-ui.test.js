import test from 'node:test';
import assert from 'node:assert/strict';
import {scalpRows} from '../v11/okx-overview.js';

test('scalper activity comparison distinguishes pending, modeled and unavailable results',t=>{
  class Element{
    style={};dataset={};children=[];
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const report={balance:1000,closed:0,minutes:1};
  const text=()=>scalpRows(report).flatMap(row=>row.children.flatMap(n=>n.textContent||[])).join(' ');
  assert.doesNotMatch(text(),/Aktivitätsfilter/);
  const study={basis:'modeled_minute_replay_before_funding',delayedEntriesExcluded:2,
    lookbackMinutes:20,minRangeFraction:0.0026,qualifying:{entries:0},skipped:{entries:0},paired:{closed:0}};
  report.activityFilterComparison=study;
  assert.match(text(),/20-Minuten-Spanne mindestens 0,26 %/);
  assert.match(text(),/0 zugelassen · 0 übersprungen · 2 verspätet · Noch kein abgeschlossener Vergleich/);
  study.qualifying.entries=study.skipped.entries=1;
  study.paired={closed:2,baselineNetUSDT:-0.8,filteredNetUSDT:-0.2,differenceUSDT:0.6};
  assert.match(text(),/2 geschlossen.*mit Filter -0,20 USDT · ohne Filter -0,80 USDT · Differenz \+0,60 USDT/);
  study.paired.filteredNetUSDT=null;
  assert.match(text(),/Ergebnis unvollständig/);
});

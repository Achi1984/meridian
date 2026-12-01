import assert from 'node:assert/strict';
import test from 'node:test';
import {gridRows} from '../v11/okx-overview.js';

test('model grid decisions distinguish candidate, pause and modeled fill bars',t=>{
  class Element{
    style={};dataset={};children=[];
    append(...items){this.children.push(...items);}
  }
  const old=globalThis.document;
  globalThis.document={createElement:()=>new Element()};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const account={fills:0,equity:1012};
  const report={bars:286,accounts:{model:{...account},fixed:account,adaptive:account},
    decisions:{full:0,half:0,pause:154}};
  const details=()=>gridRows(report)[3].children.map(x=>x.textContent);
  const legacy=details();
  report.modelGateBars={noAdaptiveQuote:132,insufficientNeighbors:0,nonpositiveScore:154,
    full:0,half:0,permittedWithFill:0,permittedWithoutFill:0};
  assert.match(details().at(-1),/286 Kerzen · 132 ohne adaptive Limits.*154 pausiert bei Modellwertung ≤ 0 · Keine Freigabe/);
  assert.match(gridRows(report)[2].children[2].textContent,/Wertänderung des Startbestands/);
  Object.assign(report.modelGateBars,{insufficientNeighbors:4,nonpositiveScore:144,
    full:2,half:4,permittedWithFill:3,permittedWithoutFill:3});
  report.decisions={full:2,half:4,pause:148};
  report.accounts.model.fills=5;
  assert.match(details().at(-1),/4 pausiert wegen zu weniger Trainingsbeispiele.*voller Größe auf 2 Kerzen, mit halber Größe auf 4 · davon 3 mit und 3 ohne modellierte Ausführung/);
  report.accounts.model.fills=7;
  assert.equal(details().at(-1),'KI-Filter · Entscheidungsdaten unvollständig');
  report.accounts.model.fills=5;
  report.modelGateBars.permittedWithoutFill=4;
  assert.equal(details().at(-1),'KI-Filter · Entscheidungsdaten unvollständig');
  report.modelGateBars=null;
  assert.equal(details().at(-1),'KI-Filter · Entscheidungsdaten unvollständig');
  delete report.modelGateBars;
  report.accounts.model.fills=0;
  assert.deepEqual(details(),legacy);
});

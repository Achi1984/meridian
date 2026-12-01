import test from 'node:test';
import assert from 'node:assert/strict';
import {fibExitEvidence, matchFibDemo} from '../v11/okx-demo-report.js';

const signal = {frame:'15m',bar:1796079600000,side:'buy'};
const frameMs = 15 * 60000;

test('Fib demo evidence pairs on frame, signal bar, and side',()=>{
  const expected={...signal,id:'paired'};
  const demo=[
    {...expected,side:'sell',id:'opposite-side'},
    {...expected,frame:'30m',id:'different-frame'},
    expected
  ];
  assert.equal(matchFibDemo(signal,demo),expected);
  assert.equal(matchFibDemo(signal,demo.slice(0,2)),null);
  assert.equal(matchFibDemo(signal,[expected,{...expected,id:'duplicate'}]),null);
});

test('15m snapshot signal presents independent paper, OKX trigger, and fill evidence',()=>{
  const paper={...signal,state:'closed',exitCandleAt:signal.bar+frameMs,exitReason:'stop'};
  const demo={...signal,state:'closed',okxExitTrigger:{slTriggerPx:'95',slTriggerPxType:'mark'},
    okxExitFill:{avgPx:'94.8',fillTime:1796080575000}};
  const evidence=fibExitEvidence(paper,[demo],frameMs);
  assert.equal(evidence.order,demo);
  assert.equal(evidence.paperCandleAt,signal.bar+2*frameMs);
  assert.equal(evidence.paperReason,'Stopp ausgelöst');
  assert.deepEqual(evidence.configuredLevels,['Stop-Loss 95 (mark)']);
  assert.deepEqual(evidence.triggerDetails,[]);
  assert.equal(evidence.fillPrice,'94.8');
  assert.equal(evidence.fillTime,1796080575000);
});

test('historical Fib rows keep missing paper and trigger evidence unknown',()=>{
  const legacyPaper={...signal,state:'closed',exit:'95'};
  const legacyDemo={...signal,state:'closed',exit:'94.8',exitFillAt:1796080575000};
  const evidence=fibExitEvidence(legacyPaper,[legacyDemo],frameMs);
  assert.equal(evidence.paperCandleAt,null);
  assert.equal(evidence.paperReason,null);
  assert.deepEqual(evidence.triggerDetails,[]);
  assert.equal(evidence.fillPrice,'94.8');
  assert.equal(evidence.fillTime,1796080575000);
  assert.deepEqual(fibExitEvidence(signal,[],frameMs).triggerDetails,[]);
  assert.equal(fibExitEvidence(signal,[],frameMs).fillPrice,null);
});

test('Fib details omit empty venue fields and label a reported order price separately',()=>{
  const demo={...signal,okxExitTrigger:{state:'effective',actualSide:'sl',tpTriggerPx:' ',tpTriggerPxType:'last',
    slTriggerPx:' 95 ',slTriggerPxType:' ',actualPx:' 94.8 ',triggerTime:''},
    okxExitFill:{avgPx:'  '}};
  const evidence=fibExitEvidence(signal,[demo],frameMs);
  assert.deepEqual(evidence.configuredLevels,['Stop-Loss 95']);
  assert.deepEqual(evidence.triggerDetails,['Stop-Loss','OKX-Orderpreis (actualPx) 94.8']);
  assert.equal(evidence.fillPrice,null);
  demo.okxExitTrigger={tpTriggerPx:'',slTriggerPx:' ',actualPx:'',triggerTime:' '};
  demo.exit='94.6';
  const legacy=fibExitEvidence(signal,[demo],frameMs);
  assert.deepEqual(legacy.triggerDetails,[]);
  assert.equal(legacy.fillPrice,'94.6');
});

test('frozen Fib divergence keeps the 15m demo close separate from the simultaneous 30m paper trade', () => {
  // Public fib-demo.json at b820f1fdf9bc63dcf5c50fe72fc564fe9b89b8a1.
  const paper15 = {...signal, state:'closed', entry:'59600', exit:'61821.4'};
  const paper30 = {...signal, frame:'30m', state:'closed', entry:'59569.5', exit:'61821.4'};
  const demo = [{...signal, id:'MerFib15m1796079600000', state:'closed',
    fill:'59655', exit:'59592', exitFillAt:1796083109915}];

  const paired = fibExitEvidence(paper15, demo, frameMs);
  assert.equal(paired.fillPrice, '59592');
  assert.equal(paired.fillTime, 1796083109915);
  assert.equal(paired.paperReason, null);
  assert.equal(paired.paperCandleAt, null);
  assert.deepEqual(paired.triggerDetails, []);

  const unpaired = fibExitEvidence(paper30, demo, 2 * frameMs);
  assert.equal(unpaired.order, null);
  assert.equal(unpaired.fillPrice, null);
  assert.equal(unpaired.fillTime, null);
});

test('frozen 30m Fib close keeps confirmed fill and unknown final trigger evidence', () => {
  const paper = {frame:'30m',bar:1796090400000,side:'buy',state:'closed',exit:'58774'};
  const demo = [{...paper,id:'MerFib30m1796090400000',
    okxExitTrigger:{state:'live'},exit:'58774'}];
  const evidence = fibExitEvidence(paper,demo,30*60000);

  assert.equal(evidence.order,demo[0]);
  assert.deepEqual(evidence.configuredLevels,[]);
  assert.deepEqual(evidence.triggerDetails,[]);
  assert.equal(evidence.fillPrice,'58774');
  assert.equal(evidence.fillTime,null);
});

test('live protection with both thresholds has no activation evidence', () => {
  const trigger = {state:'live', tpTriggerPx:'110', slTriggerPx:'95', triggerTime:'0'};
  const demo = {...signal,okxExitTrigger:trigger};
  const evidence = fibExitEvidence(signal,[demo],frameMs);
  assert.deepEqual(evidence.configuredLevels,['Take-Profit 110','Stop-Loss 95']);
  assert.deepEqual(evidence.triggerDetails,[]);
  trigger.state = 'effective';
  assert.deepEqual(fibExitEvidence(signal,[demo],frameMs).triggerDetails,
    ['Ausgelöst · Ausstiegsgrund unbekannt']);
});

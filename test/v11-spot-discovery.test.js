import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mountSpotDiscovery, SPOT_DISCOVERY_SOURCE, FORWARD_PAPER_SOURCE, FIRST_SAMPLE_SOURCE} from '../v11/spot-discovery.js';

class Element {
  constructor(tag, doc) { this.tagName = tag; this.ownerDocument = doc; this.children = []; this.events = {}; this.value = ''; }
  set textContent(value) { this.value = value; this.children = []; }
  get textContent() { return this.value + this.children.map(node => node.textContent).join(''); }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.value = ''; this.children = nodes; }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(name, fn) { this.events[name] = fn; }
}
const now = Date.parse('2026-12-02T12:00:00Z');
const report = () => ({
  schemaVersion: 1, observedAt: '2026-12-02T11:00:00Z',
  coverage: {status:'partial', pages:[{page:1,status:'ok'}, {page:2,status:'failed',error:'timeout'}],
    uniqueAssets:2, duplicateIds:['z'], staleAssets:['z'], rankCoverage:{status:'complete',expectedAssets:1000,observedAssets:1000,uniqueRanks:1000},
    priceFreshness:{current:1,stale:1,unknown:0}, interval:{eligible:2,available:1,unavailable:1}, listings:'unavailable',
    capabilities:{continuousIntervals:'unavailable',markets101To1000:{status:'unknown',reason:'mapping_pending'},liquidity:'unavailable'}},
  assets: [
    {id:'z', symbol:'ZZ', name:'Second', rank:2, band:'top', reason:'moved', entry:'known',
      intervals:{status:'unavailable',market:{status:'unknown',reason:'mapping_pending'}}},
    {id:'a', symbol:'<img src=x onerror=alert(1)>', name:'First', rank:1, band:'top', reason:'<script>bad</script>', entry:'new',
      metrics:{priceUsd:42,volume24hUsd:1200,marketCapUsd:5000,relativeStrengthPct:3,liquidityUsd:null},
      history:[{date:'2026-12-01',rank:4}], rankMovement:3, fresh:true, observedAt:'2026-12-02T10:59:00Z',
      intervals:{status:'available',market:{exchange:'binance',symbol:'BTCUSDT',quote:'USDT'},
        fiveMinute:{closeQuote:43,volumeQuote:250,startAt:'start',endAt:'end'}}}
  ],
  signals:[{id:'a',type:'new',market:{exchange:'binance',symbol:'BTCUSDT',quote:'USDT'},reason:'observed',firstObservedAt:'2026-12-02T11:00:00Z',
    eventId:'event-1',detectedAt:'2026-12-02T11:00:00Z',rank:350,rankObservedAt:'2026-12-02T10:59:00Z',
    marketStatus:'verified',quote:{price:42,currency:'USDT',source:'ticker'},quoteAt:'2026-12-02T11:30:00Z',quoteStatus:'observed'},
    {id:'z',type:'new',market:null,marketStatus:'unknown',marketReason:'no_verified_market',
      quote:null,quoteAt:null,quoteStatus:'unknown',quoteReason:'no_closed_candle'}]
});
function fixture(replies, paperReplies = [], sampleReplies = [], access) {
  const doc = {createElement: tag => new Element(tag, doc)};
  const section = new Element('details', doc), calls = [], timers = [];
  let clock = now;
  const refresh = mountSpotDiscovery(section, {access, now:()=>clock, schedule:(fn,delay)=>{timers.push({fn,delay}); return timers.length;},
    cancel:()=>{}, fetchImpl:async (...args) => {
    if (args[0] === FORWARD_PAPER_SOURCE) return paperReplies.shift() ?? {status:404,ok:false};
    if (args[0] === FIRST_SAMPLE_SOURCE) {
      calls.push(args);
      return sampleReplies.shift() ?? {status:404,ok:false};
    }
    calls.push(args);
    const reply = replies.shift();
    if (reply instanceof Error) throw reply;
    return reply;
  }});
  return {section, calls, refresh, timers, setNow:value=>{clock=value;}};
}
const response = data => ({ok:true, status:200, json:async()=>data});
const privateResponse = data => {
  const bytes = new TextEncoder().encode(JSON.stringify(data));
  let sent = false;
  return {ok:true,status:200,headers:{get:()=>null},body:{getReader:()=>({
    read:async()=>sent ? {done:true} : (sent=true,{done:false,value:bytes}),
    cancel:async()=>{},releaseLock:()=>{}
  })}};
};
function unlocked() {
  let token = 'secret', clear, revalidate;
  return {getToken:()=>token, registerReader:(fn,retry)=>{clear=fn;revalidate=retry;},
    lock:()=>{token=null;clear();}, unlock:()=>{token='new-token';revalidate();}};
}
const sample = () => ({
  protocol:'sampled-first-sample-v1',mode:'observe_only',observedAt:'2026-12-02T11:00:00Z',
  assessment:{status:'provisional',assetIdentity:{id:'xyz',symbol:'XYZ'},rank:300,
    rankBand:'101-500',rankObservedAt:'2026-12-02T10:59:00Z',barEndMs:now-3600000,
    decision:{status:'candidate',rawMatch:true},
    route:{exchange:'okx',symbol:'XYZ-USDT'}},
  previousAssessment:{status:'confirmed',assetIdentity:{id:'earlier',symbol:'ABC'},rank:700,
    decision:{status:'candidate',rawMatch:true},
    route:{exchange:'okx',symbol:'ABC-USDT'},
    rankBand:'501-1000',rankObservedAt:new Date(now-7300000).toISOString(),barEndMs:now-7250000,receiptCheckedAtMs:now-3600000,
    firstAvailable:{commit:'a'.repeat(40),observedAtMs:now-7200000,availableAtMs:now-7100000}}
});
const sampleResponse = privateResponse;

test('authenticated first assessment separates current candidate and prior confirmation',async()=>{
  const access=unlocked(), f=fixture([response(report())],[],[sampleResponse(sample())],access);
  await f.refresh();
  assert.match(f.section.textContent,/Radar · XYZ · #300 · .*12:00 Wien · Vorläufiger KandidatFrühere bestätigte Warnung · ABC · Erstveröffentlichung des Kandidaten: .*11:01 Wien/);
  assert.match(f.section.textContent,/Aktuell · XYZ · ID: xyz · Route: okx \/ XYZ-USDT/);
  assert.match(f.section.textContent,/Frühere Warnung · ABC · ID: earlier · Route: okx \/ ABC-USDT/);
  const call=f.calls.find(call=>call[0]===FIRST_SAMPLE_SOURCE);
  assert.equal(call[1].headers.authorization,undefined);
  assert.equal(call[1].headers.accept,'application/vnd.github.raw+json');
  assert.equal(call[1].credentials,'omit');
  access.lock();
  assert.match(f.section.textContent,/Meridian entsperren für die Erstbewertung/);
  assert.doesNotMatch(f.section.textContent,/Frühere bestätigte Warnung/);
});

test('assessment states, partial data and unverified previous warning stay distinct',async()=>{
  for (const [status,label] of [['no_match','Kein Regel-Treffer'],['gaps','Unzureichende Daten'],
    ['no_sample','Stichprobe nicht belegt'],['unavailable','Erstbewertung nicht verfügbar'],['cooldown','Sperrzeit zurückgestellt'],
    ['unknown_rank','Rang nicht belegt'],['future_status','Unzureichende Daten']]) {
    const data=sample(); data.assessment.status=status;
    if (status==='no_match') data.assessment.decision={status:'no_match',rawMatch:false};
    data.previousAssessment.firstAvailable.availableAtMs=now+1;
    const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
    assert.ok(f.section.textContent.includes(label));
    assert.doesNotMatch(f.section.textContent,/Frühere bestätigte Warnung/);
  }
  const data=sample(); data.assessment.rank=null;
  const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
  assert.match(f.section.textContent,/Rang unbekannt.*Unzureichende Daten/);
  assert.doesNotMatch(f.section.textContent,/Vorläufiger Kandidat/);
  const partial=sample(); delete partial.assessment.decision;
  const g=fixture([response(report())],[],[sampleResponse(partial)],unlocked()); await g.refresh();
  assert.match(g.section.textContent,/Unzureichende Daten/);
  assert.doesNotMatch(g.section.textContent,/Vorläufiger Kandidat/);
});

test('unverified ranks remain confined to details and ticker is readable in the heading',async()=>{
  for (const [status,label] of [['unknown_rank','Rang nicht belegt'],['ambiguous_identity','Identität nicht eindeutig']]) {
    const data=sample();
    data.assessment={...data.assessment,status,rank:109,assetIdentity:{id:'layerzero',symbol:'zro'}};
    const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
    const radar=f.section.children.find(node=>node.className==='spot-first-sample');
    assert.ok(radar.children[0].textContent.includes(label));
    assert.match(radar.children[0].textContent,/Radar · ZRO/);
    assert.doesNotMatch(radar.children[0].textContent,/#109/);
    assert.match(radar.children.at(-1).textContent,/Gemeldeter Rang \(unbestätigt\): #109/);
  }
});

test('evaluated outcomes require coherent route, rank evidence and candle time',async()=>{
  const observed=Date.parse(sample().observedAt);
  const mutations=[
    a=>{delete a.route;}, a=>{a.route={exchange:'okx',symbol:'OTHER-USDT'};},
    a=>{a.route={exchange:'other',symbol:'XYZ-USDT'};},
    a=>{delete a.rankBand;}, a=>{a.rankBand='501-1000';},
    a=>{delete a.rankObservedAt;}, a=>{a.rankObservedAt='2026-12-02T10:59:00';},
    a=>{a.rankObservedAt=new Date(observed+1).toISOString();},
    a=>{a.rankObservedAt=new Date(observed-3600001).toISOString();},
    a=>{delete a.barEndMs;}, a=>{a.barEndMs=observed+300000;},
    a=>{a.barEndMs=observed-900000;}, a=>{a.barEndMs=observed-1;}
  ];
  for (const status of ['provisional','no_match']) {
    for (const mutate of mutations) {
      const data=sample(); data.assessment.status=status;
      if (status==='no_match') data.assessment.decision={status:'no_match',rawMatch:false};
      mutate(data.assessment);
      const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
      const radar=f.section.children.find(node=>node.className==='spot-first-sample');
      assert.match(radar.children[0].textContent,/Unzureichende Daten/);
      assert.doesNotMatch(radar.children[0].textContent,/Vorläufiger Kandidat|Kein Regel-Treffer/);
    }
    const data=sample(); data.assessment.status=status;
    if (status==='no_match') data.assessment.decision={status:'no_match',rawMatch:false};
    data.assessment.rank=700;
    data.assessment.rankBand='501-1000';
    data.assessment.rankObservedAt=new Date(observed-3600000).toISOString();
    data.assessment.barEndMs=observed-600000;
    data.assessment.route={exchange:'binance',symbol:'XYZUSDT'};
    const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
    const radar=f.section.children.find(node=>node.className==='spot-first-sample');
    assert.match(radar.children[0].textContent,status==='no_match' ? /Kein Regel-Treffer/ : /Vorläufiger Kandidat/);
  }
});

test('missing, future, mismatched and stale samples do not claim current observations',async()=>{
  for (const [mutate,label] of [
    [d=>{d.observedAt='2026-12-02T10:59:00Z';},/stimmen nicht überein/],
    [d=>{d.observedAt='2026-12-03T11:00:00Z';},/zukünftig/],
    [d=>{d.observedAt=null;},/Zeitpunkt.*unbekannt/],
    [d=>{d.observedAt='2026-12-01T11:00:00Z';},/veraltet/]
  ]) {
    const data=sample(); mutate(data);
    const f=fixture([response(report())],[],[sampleResponse(data)],unlocked()); await f.refresh();
    assert.match(f.section.textContent,label);
    assert.doesNotMatch(f.section.textContent,/Vorläufiger Kandidat/);
  }
  for (const reply of [sampleResponse(null),privateResponse({private:false,firstSample:sample()}),
    {status:503,ok:false}]) {
    const f=fixture([response(report())],[],[reply],unlocked()); await f.refresh();
    assert.match(f.section.textContent,/Erstbewertung nicht verfügbar/);
  }
  const f=fixture([response(report())],[],[sampleResponse(sample())],unlocked()); await f.refresh();
  f.setNow(now+60*60000);
  for (const timer of f.timers.filter(timer=>timer.delay===60*60000)) timer.fn();
  assert.match(f.section.textContent,/Erstbewertung veraltet/);
  assert.match(f.section.textContent,/Frühere bestätigte Warnung · ABC/);
});

test('unlock queues a fresh read when an older main snapshot is still pending',async()=>{
  const doc = {createElement: tag => new Element(tag, doc)};
  const section = new Element('details', doc), access=unlocked(), calls=[];
  section.open=true;
  let releaseMain;
  const pendingMain = new Promise(resolve=>{releaseMain=resolve;});
  let mainCalls=0;
  const refresh=mountSpotDiscovery(section,{access,now:()=>now,schedule:()=>0,cancel:()=>{},fetchImpl:async (url,options)=>{
    calls.push([url,options]);
    if(url===FORWARD_PAPER_SOURCE) return {status:404,ok:false};
    if(url===FIRST_SAMPLE_SOURCE) return sampleResponse(sample());
    if(++mainCalls===1) return pendingMain;
    return response(report());
  }});
  const first=refresh();
  await Promise.resolve();
  access.lock();
  access.unlock();
  releaseMain(response(report()));
  await first;
  for(let i=0;i<20 && calls.filter(call=>call[0]===FIRST_SAMPLE_SOURCE).length<2;i++)
    await new Promise(resolve=>setImmediate(resolve));
  for(let i=0;i<20 && !section.textContent.includes('Vorläufiger Kandidat');i++)
    await new Promise(resolve=>setImmediate(resolve));
  assert.equal(calls.filter(call=>call[0]===FIRST_SAMPLE_SOURCE).length,2);
  assert.match(section.textContent,/Vorläufiger Kandidat/);
  assert.equal(calls.filter(call=>call[0]===FIRST_SAMPLE_SOURCE)[1][1].headers.authorization,undefined);
});

test('404 and expired reads leave the main panel usable without a warning',async()=>{
  const access=unlocked(), f=fixture([response(report())],[],[{ok:false,status:404}],access);
  await f.refresh();
  assert.match(f.section.textContent,/Noch keine Erstbewertung veröffentlicht/);
  let start,release;const started=new Promise(resolve=>{start=resolve;});
  const delayed=new Promise(resolve=>{release=resolve;});
  const reply=sampleResponse(sample());
  const read=reply.body.getReader();
  reply.body.getReader=()=>({...read,read:async()=>{start();await delayed;return read.read();}});
  const g=fixture([response(report())],[],[reply],access);
  const wait=g.refresh();await started;access.lock();release();await wait;
  assert.match(g.section.textContent,/Meridian entsperren/);
  assert.doesNotMatch(g.section.textContent,/Vorläufiger Kandidat|Frühere bestätigte Warnung/);
});

test('bounded public transport rejects oversized data and isolates a denied source',async()=>{
  const oversized=privateResponse({private:true,firstSample:sample()});
  oversized.headers.get=()=>String(65537);
  const huge=sample(); huge.padding='x'.repeat(65537);
  for (const reply of [oversized,sampleResponse(huge)]) {
    const f=fixture([response(report())],[],[reply],unlocked()); await f.refresh();
    assert.match(f.section.textContent,/Erstbewertung nicht verfügbar/);
    assert.doesNotMatch(f.section.textContent,/Vorläufiger Kandidat/);
  }
  const access=unlocked(), f=fixture([response(report())],[],[{status:401,ok:false}],access);
  await f.refresh();
  assert.equal(access.getToken(),'secret');
  assert.match(f.section.textContent,/Erstbewertung nicht verfügbar/);
});

const forward = () => ({
  schema:'EMERGING_SPOT_PAPER_FORWARD_V2', generatedAt:now,
  source:{generation:'published',status:'partial',stale:true},
  counts:{detected:2,awaitingQuote:0,paperOpened:1,pendingExit:1},
  quoteFeed:{source:'okx-eea-public-depth'},lastObservation:{sourceTime:now-60000}
});
test('paper counts and Vienna timestamps remain independent of unavailable ranking',async()=>{
  const f = fixture([{status:404}], [response(forward())]); await f.refresh();
  assert.match(f.section.textContent,/Paper-DepotsStand · .*13:00 Wien/);
  assert.match(f.section.textContent,/Erkannte Signale2Warten auf Kaufkurs0Eröffnete Paper-Einstiege1Ausstehende Verkäufe1/);
  assert.match(f.section.textContent,/OKX Europe · .*12:59 Wien/);
  f.setNow(now + 30*60000); f.timers[0].fn();
  assert.match(f.section.textContent,/Letzter Stand · .*veraltet/);
  await f.refresh();
  assert.match(f.section.textContent,/Abruf fehlgeschlagen.*Erkannte Signale2/);
});
test('missing report or unobserved baseline never renders four observed zeroes',async()=>{
  const empty = forward();
  empty.source={status:'unavailable',generation:'commit-with-no-scanner-data'}; empty.lastObservation=null;
  empty.counts={detected:0,awaitingQuote:0,paperOpened:0,pendingExit:0};
  const f=fixture([response(report()),response(report())],[{status:404},response(empty)]);
  await f.refresh();
  assert.match(f.section.textContent,/Depotbericht derzeit nicht verfügbar/);
  await f.refresh();
  assert.match(f.section.textContent,/Noch kein Scannerstand für die Depots/);
  assert.doesNotMatch(f.section.textContent,/Erkannte Signale0/);
});

test('read-only snapshot renders ranked assets, provenance, coverage and untrusted strings as text', async()=>{
  const f = fixture([response(report())]); await f.refresh();
  const result = f.section.textContent;
  assert.match(result, /2026-12-02T11:00:00Z/);
  assert.match(result, /keine kontinuierliche 5-\/15-Minuten-Überwachung/);
  assert.match(result, /belegen weder Liquidität noch Handelbarkeit/);
  assert.match(result, /Status: partial/);
  assert.match(result, /Scanner · Ränge 1–1\.000 vollständig · Snapshot-Preise: aktuell 1 · veraltet 1 · unbekannt 0/);
  assert.match(result, /Seite 2: failed · timeout/);
  assert.match(result, /Veraltete Assets: 1/);
  assert.match(result, /Intervalle bei Snapshot-Erstellung verfügbar: 1 \/ 2 · nicht verfügbar: 1/);
  assert.match(result, /Märkte Rang 101–1000: unknown · Grund: mapping_pending/);
  assert.match(result, /Markt: unknown · Grund: mapping_pending/);
  assert.match(result, /Intervallstatus bei Snapshot-Erstellung: available/);
  assert.match(result, /Kandidatenstatus bei Snapshot-Erstellung \(keine Handelsfreigabe\)/);
  assert.match(result, /belegt keine Abwesenheit/);
  assert.ok(result.indexOf('#1') < result.indexOf('#2'));
  assert.match(result, /<img src=x onerror=alert\(1\)>/);
  assert.match(result, /<script>bad<\/script>/);
  assert.match(result, /new · binance · BTCUSDT · USDT · observed/);
  assert.match(result, /Ereignis: event-1 · Erkannt: 2026-12-02T11:00:00Z · Rang bei Erkennung: 350 · Rang beobachtet: 2026-12-02T10:59:00Z/);
  assert.match(result, /Kursbeobachtung \(keine Aussage zu Liquidität oder Handelbarkeit\): 42 USDT · Quelle: ticker · Zeitpunkt: 2026-12-02T11:30:00Z/);
  assert.match(result, /Marktstatus: unknown · Grund: no_verified_market/);
  assert.match(result, /Status: unknown · Grund: no_closed_candle/);
  assert.match(result, /Preis: 42 USD · 24h-Volumen: 1[\s.]200 USD/);
  assert.match(result, /Rangänderung seit 2026-12-01: \+3 Plätze/);
  assert.match(result, /5 Minuten \(Snapshot\): Schluss 43 · Volumen 250 USDT/);
  assert.match(result, /15 Minuten \(Snapshot\): Schluss nicht verfügbar/);
  assert.equal(f.calls[0][0], SPOT_DISCOVERY_SOURCE);
  assert.equal(f.calls[0][1].credentials, 'omit');
  assert.equal(f.calls[0][1].cache, 'no-store');
  assert.equal(f.calls[0][1].headers.Accept, 'application/vnd.github.raw+json');
  assert.ok(f.section.children.some(node => node.role === 'status' && node.textContent.includes('Beobachtet:')));
});

test('legacy scanner snapshots keep unknown rank and price coverage explicit',async()=>{
  const data=report();
  delete data.coverage.rankCoverage;
  delete data.coverage.priceFreshness;
  const f=fixture([response(data)]); await f.refresh();
  assert.match(f.section.textContent,/Scanner · Rangabdeckung nicht verfügbar · Snapshot-Preise: aktuell nicht verfügbar · veraltet nicht verfügbar · unbekannt nicht verfügbar/);
});

test('interval sample uses actual band sizes and preserves unknown coverage',async()=>{
  const partial=report(), legacy=report(), malformed=report();
  partial.coverage.interval.byBand={top500:{available:0,eligible:387},top1000:{available:3,eligible:499}};
  malformed.coverage.interval.byBand={top500:{available:4,eligible:2},top1000:{available:0,eligible:0}};
  const f=fixture([response(partial),response(legacy),response(malformed)]);
  await f.refresh();
  assert.match(f.section.textContent,/Intervall-Stichprobe im Snapshot · Rang 101–500: 0 von 387 · Rang 501–1.000: 3 von 499/);
  await f.refresh();
  assert.match(f.section.textContent,/Rang 101–500: unbekannt · Rang 501–1.000: unbekannt/);
  await f.refresh();
  assert.match(f.section.textContent,/Rang 101–500: unbekannt · Rang 501–1.000: 0 von 0/);
});

test('daily-history summary uses producer thresholds and actual partial-snapshot rows',async()=>{
  const data=report();
  data.coverage.uniqueAssets=999;
  data.assets=[
    {persistenceDays:0},
    {persistenceDays:1},
    {persistenceDays:2},
    {persistenceDays:3},
    {}
  ];
  const f=fixture([response(data)]); await f.refresh();
  assert.match(f.section.textContent,/Tageshistorie \(UTC\) im Snapshot · ≥1 Tag: 3\/5 · ≥3 Tage: 1\/5 · unbekannt: 1\/5/);
  assert.match(f.section.textContent,/≥3 Tage = messbare Historie, kein Einstieg\/keine Neulistung/);
});

test('daily-history summary distinguishes empty and legacy snapshots from known zeroes',async()=>{
  const empty=report(); empty.assets=[];
  const legacy=report(); legacy.assets=[{id:'one'},{id:'two',persistenceDays:null}];
  const f=fixture([response(empty),response(legacy)]);
  await f.refresh();
  assert.match(f.section.textContent,/Tageshistorie \(UTC\) im Snapshot · ≥1 Tag: 0\/0 · ≥3 Tage: 0\/0 · unbekannt: 0\/0/);
  await f.refresh();
  assert.match(f.section.textContent,/Tageshistorie \(UTC\) im Snapshot · ≥1 Tag: 0\/2 · ≥3 Tage: 0\/2 · unbekannt: 2\/2/);
});

test('emerging readiness uses outcomes and present ranks, not history days',async()=>{
  const data=report();
  data.coverage.rankCoverage={status:'partial',observedAssets:9};
  data.assets=[
    {rank:100,emerging:'not_observed'}, {rank:101,emerging:'insufficient_history',persistenceDays:8},
    {rank:500,emerging:'not_observed',persistenceDays:0},
    {rank:501,emerging:'watchlist_liquidity_unknown'}, {rank:502,emerging:'volume_unavailable'},
    {rank:503}, {rank:504,emerging:'future_status'}, {rank:1000,emerging:'insufficient_history'},
    {rank:1001,emerging:'not_observed'}, {rank:501.5,emerging:'not_observed'}, null
  ];
  const f=fixture([response(data),response(data)]); await f.refresh();
  const result=f.section.textContent;
  assert.match(result,/Ränge 1–1\.000 unvollständig \(9\/1\.000 Assets\)/);
  assert.match(result,/Rang 101–500\s*1 von 2 auswertbar/);
  assert.match(result,/Rang 501–1\.000\s*1 von 5 auswertbar/);
  assert.match(result,/Rang 101–500 · Kein Breakout: 1 · Watchlist \(Liquidität unbekannt\): 0 · Unzureichende Historie: 1 · Volumen nicht verfügbar: 0 · Ergebnis unbekannt: 0/);
  assert.match(result,/Rang 501–1\.000 · Kein Breakout: 0 · Watchlist \(Liquidität unbekannt\): 1 · Unzureichende Historie: 1 · Volumen nicht verfügbar: 1 · Ergebnis unbekannt: 2/);
  assert.match(result,/Tageshistorie zu kurz: 2 Coins/);
  const nodes = node => [node, ...node.children.flatMap(nodes)];
  const breakdown=nodes(f.section).find(node=>node.tagName==='details' && node.children[0]?.textContent==='Auswertung nach Ergebnis');
  assert.ok(breakdown);
  assert.notEqual(breakdown.open,true);
  breakdown.open=true;
  await f.refresh();
  assert.equal(nodes(f.section).find(node => node.tagName==='details' &&
    node.children[0]?.textContent==='Auswertung nach Ergebnis').open,true);
});

test('signal totals distinguish zero, truncated, unknown and contradictory lists',async()=>{
  const cases=[
    [0, [], /Signalhistorie \(alle Typen und Ränge\) · Signale gemeldet: 0 · Anzahl vollständig/],
    [5, [], /Signale gemeldet: 5 · enthalten: 0 · Signalliste unvollständig/],
    [5, [{}], /Signale gemeldet: 5 · enthalten: 1 · Signalliste unvollständig/],
    [1, [null], /Signale gemeldet: 1 · Anzahl vollständig · Einträge unvollständig oder ungültig: 1/],
    [1, [{id:'a',type:'breakout'}], /Signale gemeldet: 1 · Anzahl vollständig/],
    [undefined, [], /Signalanzahl unbekannt · im Snapshot enthalten: 0/],
    [null, [{}], /Signalanzahl unbekannt · im Snapshot enthalten: 1/],
    [0, [{}], /Signalanzahl widersprüchlich · gemeldet: 0 · enthalten: 1/]
  ];
  for (const [total, signals, expected] of cases) {
    const data=report(); data.signalCount=total; data.signals=signals; data.assets=[];
    const f=fixture([response(data)]); await f.refresh();
    assert.match(f.section.textContent,expected);
    assert.match(f.section.textContent,/Rang 101–500\s*Keine Coins erfasst/);
    assert.doesNotMatch(f.section.textContent,/Keine Signal-Daten verfügbar/);
  }
});

test('missing, malformed and empty reports never imply observed data', async()=>{
  for (const reply of [{status:404,ok:false}, response({schemaVersion:2}), new Error('offline')]) {
    const f = fixture([reply]); await f.refresh();
    assert.match(f.section.textContent, /nicht verfügbar|nicht abrufbar/);
    assert.doesNotMatch(f.section.textContent, /#1/);
  }
  const empty = report(); empty.observedAt = null; empty.coverage = {status:'unavailable'};
  empty.assets = []; empty.signals = [];
  const f = fixture([response(empty)]); await f.refresh();
  assert.match(f.section.textContent, /Datenstand nicht verfügbar/);
  assert.match(f.section.textContent, /Seitenabdeckung nicht verfügbar/);
  assert.match(f.section.textContent, /Kontinuierliche Intervalle: nicht verfügbar · Märkte Rang 101–1000: nicht verfügbar · Liquidität: nicht verfügbar/);
  assert.match(f.section.textContent, /Keine Asset-Daten verfügbar/);
  assert.match(f.section.textContent, /Signalanzahl unbekannt · im Snapshot enthalten: 0/);
});

test('stale and future snapshots, fetch failure and older responses remain explicit', async()=>{
  const stale = report(); stale.observedAt = '2026-11-30T00:00:00Z';
  const old = report(); old.observedAt = '2026-11-29T00:00:00Z';
  const f = fixture([response(stale), new Error('offline'), response(old)]);
  await f.refresh(); assert.match(f.section.textContent, /Veraltet \(mindestens 2 Stunden alt\)/);
  assert.match(f.section.textContent, /Intervalle bei Snapshot-Erstellung verfügbar: 1 \/ 2/);
  assert.match(f.section.textContent, /Intervallstatus bei Snapshot-Erstellung: available/);
  assert.match(f.section.textContent, /5 Minuten \(Snapshot\): Schluss 43/);
  const historySummary = f.section.textContent.match(/Tageshistorie \(UTC\) im Snapshot · ≥1 Tag: [^·]+ · ≥3 Tage: [^·]+ · unbekannt: [^·]+/)?.[0];
  await f.refresh(); assert.match(f.section.textContent, /Abruf fehlgeschlagen; letzter Snapshot angezeigt/);
  assert.ok(historySummary && f.section.textContent.includes(historySummary));
  await f.refresh(); assert.match(f.section.textContent, /2026-11-30T00:00:00Z/);
  assert.match(f.section.textContent, /Abruf fehlgeschlagen/);
  const future = report(); future.observedAt = '2026-12-03T00:00:00Z';
  const g = fixture([response(future)]); await g.refresh();
  assert.match(g.section.textContent, /liegt in der Zukunft/);
});

test('a loaded snapshot ages out without another network request',async()=>{
  const f = fixture([response(report())]);
  await f.refresh();
  assert.match(f.section.textContent, /Datenstand jünger als 2 Stunden/);
  assert.equal(f.timers[0].delay, 60 * 60 * 1000);
  f.setNow(now + 60 * 60 * 1000); f.timers[0].fn();
  assert.match(f.section.textContent, /Veraltet \(mindestens 2 Stunden alt\)/);
  assert.equal(f.calls.length, 1);
});

test('strategy workspace mounts the lazy, mobile-friendly discovery card outside PnL',()=>{
  const bootstrap = readFileSync(new URL('../v11/strategy-workspace-bootstrap.js',import.meta.url),'utf8');
  const source = readFileSync(new URL('../v11/spot-discovery.js',import.meta.url),'utf8');
  assert.match(bootstrap, /mountSpotDiscovery\(collapsedSection\('spot-discovery-section'/);
  assert.match(source, /#spot-discovery-section\{min-width:0;overflow-wrap:anywhere\}/);
  assert.match(source, /section\.addEventListener\('toggle'/);
  assert.doesNotMatch(source, /innerHTML|paperGroupPnl/);
});

test('paper liquidity shows per-arm dated, partial net proceeds and elapsed waits',async()=>{
  const data = forward();
  data.arms = {
    hold7: {currency:'USDC',holdings:[{assetId:'example',exitDepth:{status:'observed',
      heldQuantity:12.123456789, sellableQuantity:6, lotDust:0.000000001,
      netProceeds:22.401002, sourceTime:now-60000}}]},
    trend: {currency:'USDC',holdings:[],lastExit:{assetId:'example',netProceeds:96.25,
      exitedAt:now, bidDelayMs:4500,fillDelayMs:62000}},
    hold30:{currency:'USDC',holdings:[]}
  };
  data.pendingExits=[{policy:'hold7',assetId:'example',rightCensored:true,waitingMs:120000}];
  const f=fixture([response(report())],[response(data)]); await f.refresh();
  assert.match(f.section.textContent,/Verkaufbar bei Beobachtung: 6 von 12,123456789 · .*12:59 Wien/);
  assert.match(f.section.textContent,/Netto für die verkaufbare Menge: 22,401002 USDC/);
  assert.match(f.section.textContent,/Rest unter Losgröße: 0,000000001/);
  assert.match(f.section.textContent,/Verkauf ausstehend seit 2 min 0 s/);
  assert.match(f.section.textContent,/Nettoerlös: 96,25 USDC/);
  assert.match(f.section.textContent,/ausreichenden Kaufgebot: 4,5 s/);
  assert.match(f.section.textContent,/Bis zum Paper-Verkauf: 1 min 2 s/);
  assert.doesNotMatch(f.section.textContent,/30 Tage · Verkauf/);
});

test('missing liquidity is unknown and empty legacy records add no exit section',async()=>{
  const data=forward();
  data.arms={hold7:{currency:'USDC',holdings:[{assetId:'example',exitDepth:{status:'unavailable',
    sellableQuantity:null,netProceeds:null}}]},hold30:{currency:'USDC',holdings:[{assetId:'legacy'}]}};
  const f=fixture([response(report())],[response(data)]); await f.refresh();
  assert.match(f.section.textContent,/Verkaufbare Menge unbekannt/);
  assert.doesNotMatch(f.section.textContent,/Netto für die verkaufbare Menge|30 Tage · Verkauf/);
});

test('mobile ranking pages append in order and survive a snapshot refresh', async () => {
  const snapshot = report();
  snapshot.assets = Array.from({length: 53}, (_, i) => ({rank: 53-i, symbol: 'COIN'+(53-i)}));
  const f = fixture([response(snapshot), response(snapshot)]);
  const nodes = node => [node, ...node.children.flatMap(nodes)];
  const rows = () => nodes(f.section).filter(node => node.tagName === 'li');
  const more = () => nodes(f.section).find(node => node.tagName === 'button' && node.textContent.startsWith('Weitere'));
  await f.refresh();
  assert.equal(rows().length, 25);
  assert.match(rows()[0].textContent, /#1 · COIN1 ·/);
  more().events.click();
  assert.equal(rows().length, 50);
  await f.refresh();
  assert.equal(rows().length, 50);
  assert.equal(more().textContent, 'Weitere 3 Coins anzeigen');
  more().events.click();
  assert.equal(rows().length, 53);
  assert.match(rows()[52].textContent, /#53 · COIN53 ·/);
  assert.equal(more().hidden, true);
});

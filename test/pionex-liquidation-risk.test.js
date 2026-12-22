import test from 'node:test';
import assert from 'node:assert/strict';
import {assessPionexLiquidation} from '../pionex-liquidation-risk.js';

const time = Date.UTC(2026, 11, 4);
const iso = new Date(time).toISOString();
const grid = {botOrderId:'grid1', symbol:'BTC', side:'LONG', liquidationPrice:91};
const pos = {positionId:'p1', symbol:'BTC_USDT_PERP', side:'SHORT', markPrice:100, liquidationPrice:109};

function fixture(bot = grid) {
  return {
    snapshotAt:iso, positionsObservedAt:iso, futuresPositionsComplete:true, walletStatus:'OK',
    futuresPositions:[pos],
    walletBotRisk:{snapshotAt:iso, bots:[bot], apiRows:1, detailsComplete:true,
      paginationComplete:true, supportedScope:{exclusionsVerified:true, identityComplete:true}},
    walletBotProbe:{details:[{wallet:{buOrderId:bot.botOrderId, buOrderType:'futures_grid'},
      detail:{base:'BTC.PERP', quote:'USDT'}}]}
  };
}

function check(snapshot, indexes = [{symbol:'BTC_USDT_PERP', markPrice:'100', updateTime:time}]) {
  const fetchImpl = async (url, opts) => {
    assert.equal(url, 'https://api.pionex.com/api/v1/market/indexes');
    assert.equal(opts.method, 'GET');
    assert.equal(opts.headers, undefined);
    return {ok:true, json:async () => ({result:true, timestamp:time, data:{indexes}})};
  };
  return assessPionexLiquidation(snapshot, {fetchImpl, now:() => time});
}

test('alerts for direct Pionex contract and account marks, strict threshold, stable IDs', async () => {
  const s = fixture();
  let r = await check(s);
  assert.equal(r.status, 'ALERT');
  assert.equal(r.checkedCount, 2);
  assert.deepEqual(r.alerts.map(x => x.distancePct), [9,9]);
  assert.deepEqual(r.assessedKeys, ['bot:grid1','position:p1']);
  s.walletBotRisk.bots = [{...grid, liquidationPrice:90}];
  s.futuresPositions = [{...pos, liquidationPrice:110}];
  r = await check(s);
  assert.equal(r.status, 'OK');
  assert.deepEqual(r.alerts, []);
  s.futuresPositions = [{...pos, liquidationPrice:95}];
  assert.equal((await check(s)).alerts[0].distancePct, -5);
});

test('inverse mark and normalized asset liquidation use reciprocal native contract mark', async () => {
  const s = fixture();
  s.walletBotProbe.details[0].detail = {base:'USDT', quote:'BTC', cateType:'inverse'};
  const r = await check(s, [
    {symbol:'BTC_USDT_PERP', markPrice:120, updateTime:time},
    {symbol:'USDT_BTC_PERP', markPrice:0.01, updateTime:time}
  ]);
  assert.equal(r.alerts[0].markPrice, 100);
  assert.equal(r.unknownCount, 0);
  s.walletBotProbe.details[0].detail.base = 'USD';
  assert.equal((await check(s)).unknownCount, 1);
});

test('missing, duplicate, stale and future marks do not produce false assurance', async () => {
  for (const indexes of [
    [], [{symbol:'BTC_USDC_PERP', markPrice:100, updateTime:time}],
    [{symbol:'BTC_USDT_PERP', indexPrice:100, updateTime:time}],
    Array(2).fill({symbol:'BTC_USDT_PERP', markPrice:100, updateTime:time}),
    ...[time - 16*60_000, time+1, null].map(updateTime => [{symbol:'BTC_USDT_PERP',markPrice:100,updateTime}])
  ]) {
    const r = await check(fixture(), indexes);
    assert.equal(r.status, 'ALERT_PARTIAL');
    assert.deepEqual(r.assessedKeys, ['position:p1']);
    assert.equal(r.unknownCount, 1);
  }
  const s = fixture();
  s.futuresPositions = [pos,pos];
  assert.deepEqual((await check(s)).assessedKeys, ['bot:grid1']);
  s.snapshotAt = new Date(time-16*60_000).toISOString();
  assert.equal((await check(s)).status, 'PARTIAL');
});

test('unknowns remain counted including unsupported wallet bots; missing scope blocks all-clear', async () => {
  const s = fixture();
  s.walletBotRisk.apiRows = 5;
  s.futuresPositionOmittedCount = 1;
  s.futuresPositionsComplete = false;
  assert.equal((await check(s)).unknownCount, 5);
  s.walletBotRisk.bots = [];
  s.walletBotRisk.apiRows = 0;
  s.futuresPositions = [];
  s.futuresPositionOmittedCount = 0;
  s.futuresPositionsComplete = true;
  s.walletBotRisk.supportedScope.exclusionsVerified = false;
  assert.equal((await check(s)).status, 'PARTIAL');
});

test('neutral warns for covered bound but remains unresolved if other bound is missing', async () => {
  const s = fixture({...grid, side:'NEUTRAL', liquidationUpperBound:103});
  const result = await check(s);
  assert.equal(result.status, 'ALERT_PARTIAL');
  assert.deepEqual(result.assessedKeys, ['position:p1']);
  assert.deepEqual([result.alerts[0].side,result.alerts[0].distancePct], ['NEUTRAL',3]);
});

test('legacy inverse alias requires explicit native contract, with linked mark only from that position', async () => {
  const s = fixture();
  const data = {positionId:'p1'};
  s.walletBotProbe.details[0].detail = {base:'USD', quote:'BTC', cateType:'inverse', buOrderData:data};
  s.futuresPositions = [{...pos, symbol:'USDT_BTC_PERP', markPrice:0.01}];
  assert.deepEqual((await check(s, [])).assessedKeys, ['bot:grid1','position:p1']);
  data.positionId = 'different';
  assert.deepEqual((await check(s, [])).assessedKeys, ['position:p1']);
  data.contractSymbol = 'USDT_BTC_PERP';
  data.markPrice = 0.01;
  data.markPriceUpdateTime = time;
  assert.equal((await check(s, [])).alerts.find(x => x.kind === 'bot').markPrice, 100);
  data.markPriceUpdateTime = time - 16*60_000;
  assert.deepEqual((await check(s, [])).assessedKeys, ['position:p1']);
  data.markPriceUpdateTime = time;
  data.symbol = 'BTC_USDT_PERP';
  assert.deepEqual((await check(s, [])).assessedKeys, ['position:p1']);
});

test('one reason per unknown without leaking order data or masking partial alerts', async()=>{
  const s=fixture({...grid,side:'NEUTRAL',liquidationLowerBound:95});
  s.walletBotRisk.apiRows=4;
  s.walletBotRisk.supportedScope.excludedRows=2;
  s.futuresPositionOmittedCount=1;
  const r=await check(s);
  assert.equal(r.status,'ALERT_PARTIAL');
  assert.equal(r.unknownCount,5);
  assert.deepEqual(r.unknownReasons,{FUTURES_LITE:2,BOT_OMITTED:1,POSITION_OMITTED:1,BOUNDARY:1});
  assert.equal(r.alerts[0].distancePct,5);
  assert.deepEqual(r.assessedKeys,['position:p1']);
  s.walletBotRisk.supportedScope.exclusionsVerified=false;
  assert.equal((await check(s)).unknownReasons.BOT_OMITTED,3);
});

test('missing marks, identity, side and stale reads remain distinct',async()=>{
  const s=fixture();
  s.futuresPositions=[{...pos,markPrice:null}];
  assert.deepEqual((await check(s,[])).unknownReasons,{BOT_MARK:1,POSITION_MARK:1});
  s.futuresPositions=[{...pos,positionId:null}];
  assert.deepEqual((await check(s)).unknownReasons,{IDENTITY:1});
  s.futuresPositions=[{...pos,side:'UNKNOWN'}];
  assert.deepEqual((await check(s)).unknownReasons,{SIDE:1});
  s.snapshotAt=null;
  assert.deepEqual((await check(s)).unknownReasons,{TIME:2});
});

function liteFixture(liteRisk, mixed=false) {
  const s=fixture();
  s.walletObservedAt=time;
  s.wallet={botEntries:[{buOrderId:'lite',buOrderType:'futures_lite',liteRisk}]};
  s.walletBotRisk.supportedScope.excludedRows=1;
  if (mixed) s.walletBotRisk.apiRows++;
  else {
    s.walletBotRisk.bots=[];
    s.walletBotRisk.detailsComplete=false;
    s.walletBotProbe.details=[];
    s.futuresPositions=[];
  }
  return s;
}
const native={symbol:pos.symbol,positionSide:'LONG',liquidationPrice:'91'};
test('Lite-only mark, long and short thresholds and coverage',async()=>{
  for (const [positionSide,liquidationPrice,status] of [
    ['LONG',91,'ALERT'],['SHORT',109,'ALERT'],['LONG',90,'OK'],['SHORT',110,'OK']
  ]) {
    const r=await check(liteFixture({...native,positionSide,liquidationPrice}));
    assert.equal(r.status,status);
    assert.deepEqual(r.liteCoverage,{total:1,checked:1,linked:0});
    assert.deepEqual(r.assessedKeys,['bot:lite']);
    assert.equal(r.unknownCount,0);
  }
});
test('Lite joins one assessed account ID without duplicate counts or alerts',async()=>{
  const s=liteFixture({positionId:'p1'},true);
  const r=await check(s);
  assert.equal(r.status,'ALERT');
  assert.equal(r.checkedCount,2);
  assert.equal(r.alerts.length,2);
  assert.equal(r.liteCoverage.linked,1);
  s.wallet.botEntries[0].liteRisk.positionSide='LONG';
  assert.equal((await check(s)).status,'ALERT_PARTIAL');
  s.wallet.botEntries[0].liteRisk={positionId:'p1'};
  s.futuresPositions.push(pos);
  assert.equal((await check(s)).coverageComplete,false);
});
test('Lite rejects missing, stale, conflicting or mismatched evidence',async()=>{
  for(const mutate of [
    s=>delete s.wallet.botEntries[0].liteRisk.symbol,
    s=>delete s.wallet.botEntries[0].liteRisk.positionSide,
    s=>delete s.wallet.botEntries[0].liteRisk.liquidationPrice,
    s=>s.walletObservedAt-=900001,
    s=>s.walletBotRisk.paginationComplete=false,
    s=>s.walletBotProbe.details.push({wallet:s.wallet.botEntries[0],detail:{buOrderType:'futures_grid',buOrderId:'lite'}}),
    s=>s.walletBotProbe.details.push({wallet:s.wallet.botEntries[0],detail:{buOrderType:'futures_lite',buOrderId:'other'}})
  ]) {
    const s=liteFixture({...native});mutate(s);
    assert.equal((await check(s)).coverageComplete,false);
  }
  const s=liteFixture({...native,markPrice:100,markPriceUpdateTime:time-900001});
  assert.deepEqual((await check(s,[])).unknownReasons,{LITE_MARK:1});
});

test('Lite detail must be current and internally consistent even during partial grid reads',async()=>{
  const s=liteFixture({},true);
  const envelope={wallet:s.wallet.botEntries[0],observedAt:time,
    detail:{buOrderId:'lite',buOrderType:'futures_lite',buOrderData:{...native,buOrderId:'other'}}};
  s.walletBotProbe.details.push(envelope);
  assert.deepEqual((await check(s)).unknownReasons,{LITE_ID:1});
  delete envelope.detail.buOrderData.buOrderId;
  envelope.observedAt=time-900001;
  assert.deepEqual((await check(s)).unknownReasons,{TIME:1});
  envelope.observedAt=time;
  s.walletBotRisk.supportedScope.identityComplete=false;
  const r=await check(s);
  assert.equal(r.status,'ALERT_PARTIAL');
  assert.ok(r.alerts.some(a=>a.id==='lite'));
});

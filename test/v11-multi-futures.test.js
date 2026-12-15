import test from 'node:test';
import assert from 'node:assert/strict';
import {commandPositions,walletMultiPositions} from '../v11/depot-read-bootstrap.js';

test('Multi wallet positions survive an empty standard feed and keep independent positions in one coin',()=>{
  const row={walletCategory:'FUTURES_LITE',buOrderType:'futures_lite',cateType:'inverse',
    investmentToken:'ETH',investmentAmount:0.01,profit:-0.000003,baseList:['USD']};
  const view=walletMultiPositions({walletStatus:'OK',futuresPositions:[],wallet:{
    botPaginationComplete:true,botScopeCategoriesVerified:true,botEntries:[
      {...row,buOrderId:'a'},{...row,buOrderId:'b'},{...row,buOrderId:'a'},
      {...row,buOrderId:'c',walletCategory:'TRADING_BOT',buOrderType:'futures_grid'}]}});
  assert.equal(view.complete,true);
  assert.equal(view.positions.length,2);
  assert.equal(view.positions[0].asset,'ETH');
  assert.equal(view.positions[0].profitCoin,'ETH');
  assert.equal(view.positions[0].profit,-0.000003);
  assert.equal(view.positions[0].side,undefined);
  assert.equal(walletMultiPositions({}).complete,false);
});

test('group USD values use the respective currencies and propagate partial coverage',async()=>{
  const {groupMultiPositions}=await import('../v11/depot-read-bootstrap.js');
  const coin={asset:'ETH',coin:'ETH',investment:2,profitCoin:'DAI',profit:-0.5};
  const prices={ETH:{priceInUsd:3},DAI:{priceInUsd:0.8}};
  const [group]=groupMultiPositions([coin,{...coin,profit:1.5}],prices);
  assert.equal(group.rows.length,2);
  assert.equal(group.investmentUsd,12);
  assert.ok(Math.abs(group.profitUsd-0.8)<1e-12);
  const [partial]=groupMultiPositions([coin,{...coin,profitCoin:'XYZ'}],prices);
  assert.equal(partial.profitUsd,null);
  assert.equal(partial.investmentUsd,12);
  assert.equal(partial.rows[0].profitUsd,-0.4);
});

test('personal view matches the same private ID across refresh, ignores closed or conflicting positions',async()=>{
  const {buildMultiView,applyMultiView}=await import('../v11/depot-read-bootstrap.js');
  const a={id:'sample-alpha',coin:'ETH',inverse:true,side:'SHORT',leverage:4};
  const b={...a,id:'sample-beta',side:'LONG',leverage:2};
  const view=await buildMultiView([a,b]);
  assert.ok(!view.includes(a.id)&&!view.includes('ETH'));
  const next=[{...b,side:null,leverage:null},{...a,id:'sample-new',side:null},{...a,side:'LONG'}];
  const notes=await applyMultiView(view,next);
  assert.deepEqual([...notes.keys()],[b.id]);
  assert.equal(notes.get(b.id).leverage,2);
  assert.equal((await applyMultiView(view,[{...a,coin:'BTC'},{...b,manualTerms:{side:'SHORT'}}])).size,0);
  assert.equal((await applyMultiView(view+'!',next)).size,0);
});

test('Command counts only confirmed Multi and Cross/Isolated inventories',()=>{
  const updatedAt='2026-12-10T18:00:00Z',at=Date.parse(updatedAt);
  const a={updatedAt,walletStatus:'OK',wallet:{botPaginationComplete:true,
    botScopeCategoriesVerified:true,botEntries:[]},futuresPositionsComplete:true,futuresPositions:[]};
  assert.deepEqual(commandPositions(a,'OK'),{at,until:at+900000,multi:0,cross:0});
  assert.equal(commandPositions(a,'ERROR'),null);
  assert.equal(commandPositions({...a,updatedAt:'bad'},'OK'),null);
  const rows=[{positionSide:'BOTH',netSize:-0.5},{side:'LONG',sizeLong:5},{side:'SHORT',sizeShort:0}];
  assert.equal(commandPositions({...a,futuresPositions:rows},'OK').cross,2);
  assert.equal(commandPositions({...a,futuresPositions:[...rows,{}]},'OK').cross,null);
  assert.equal(commandPositions({...a,futuresPositionsComplete:false},'OK').cross,null);
  assert.equal(commandPositions({...a,walletStatus:'UNKNOWN'},'OK').multi,null);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {walletMultiPositions} from '../v11/depot-read-bootstrap.js';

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

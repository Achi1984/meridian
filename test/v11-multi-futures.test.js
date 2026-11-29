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

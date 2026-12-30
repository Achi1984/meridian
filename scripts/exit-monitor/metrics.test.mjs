import test from 'node:test'
import assert from 'node:assert/strict'
import {metrics,frozenGap} from './metrics.mjs'

const H=3600000, end=Date.UTC(2026,11,30), start=end-14*24*H, now=end+H
const rules={prior_bars:48,bar_minutes:30,stop_pct:2,target_pct:6,max_hold_hours:24,
  initial_usdt:1000,stake_usdt:100,fee_per_side:0.0008,impact_per_side:0.0005,
  entry:'close strictly outside previous channel; modeled next bar open',
  exit:'opposing breakout, 24 hours, 2% stop or 6% target; stop first on double touch',
  funding:'OKX realized rate multiplied by confirmed 1m opening mark',
  mode:'post-admission completed-candle model, including scheduler catch-up; no quote fills'}

function fixture(exit=start+4*H) {
  const b={entryBar:start,exitBar:exit,entry:100,exit:100,fees:{compound:0.1},
    funding:{compound:0},net:{compound:-0.1},unverifiedFundingHours:[],
    entryObservedAt:start+H,exitObservedAt:exit+H}
  const btc={instrument:'BTC-USDT-SWAP',version:1,phase:'running',start:1795888800000,
    asOf:end,cursor:end,bots:{Short:{trades:[b],compound:{closed:1,balance:999.9}}}}
  const gross=0,slippage=100/1.0005*0.001,fees=100/1.0005*0.0016,net=-slippage-fees
  const w={entry_ms:start+H,exit_bar_ms:start+3*H,entry_receipt_ms:start+2*H,
    exit_receipt_ms:start+4*H,side:1,entry_fill:1.0005,exit_fill:0.9995,
    gross,slippage,fees,net,funding_paid:0}
  const wld={instrument:'WLD-USDT-SWAP',schema:1,mode:'forward_paper',orders_placed:false,
    start_ms:1797012000000,rules:{...rules},next_ms:end,observed_ms:end,
    accounts:{baseline:{ledger:[w],net,fees,slippage,trades:1,funding_paid:0}}}
  return {btc,wld,b,w}
}

test('joint loss and overlap are counted separately, no fabricated benchmark',()=>{
  const {btc,wld}=fixture()
  assert.deepEqual(metrics(btc,wld,now),{quality:'ok',commonLossDays:1,simultaneousPairs:1,
    budget:'shared_cap',backtest:'unavailable',gapPP:null})
  const touching=fixture(start+H)
  assert.equal(metrics(touching.btc,touching.wld,now).simultaneousPairs,0)
})
test('loss days use net of all trades; upper boundary excluded',()=>{
  const {btc,wld,b}=fixture(start+H)
  const book=btc.bots.Short
  book.trades.push({...b,entryBar:start+5*H,exitBar:start+6*H,
    entryObservedAt:start+6*H,exitObservedAt:start+7*H,net:{compound:0.2},funding:{compound:0.3}})
  book.compound.closed++
  book.compound.balance+=0.2
  assert.equal(metrics(btc,wld,now).budget,'hold')
  book.trades.push({...b,entryBar:end,exitBar:end,entryObservedAt:now,exitObservedAt:now})
  book.compound.closed++
  book.compound.balance-=0.1
  btc.cursor=btc.asOf=now
  assert.equal(metrics(btc,wld,now).commonLossDays,0)
})
test('unverified funding, invalid receipts, stale sources or altered costs never imply zero risk',()=>{
  for (const change of [x=>x.b.unverifiedFundingHours.push(start),x=>x.wld.next_ms-=H,
    x=>x.wld.observed_ms=now+1,x=>x.w.entry_ms=x.w.exit_bar_ms+H,x=>x.w.gross++,
    x=>x.btc.bots.Short.compound.balance++,x=>x.wld.rules.stake_usdt++,
    x=>x.w.exit_receipt_ms=null,x=>x.wld.orders_placed=true]) {
    const x=fixture()
    change(x)
    const result=metrics(x.btc,x.wld,now)
    assert.equal(result.quality,'incomplete')
    assert.equal(result.commonLossDays,null)
    assert.equal(result.simultaneousPairs,null)
    assert.equal(result.budget,'unavailable')
  }
})
test('paper minus reviewed backtest requires exact scope, starting balance and verified costs',()=>{
  const paper={start,end,opening:1000,net:5}
  const ref={start,end,strategy:'WLD-USDT-SWAP/baseline/v1',basis:'closed-exit-bar-UTC',
    opening:1000,rules,frozenAt:start-1,completedAt:end,receipt:'a'.repeat(64),net:10,costsVerified:true}
  assert.equal(frozenGap(ref,paper),-0.5)
  for(const override of [{start:start-H},{end:end+H},{opening:999},{rules:{...rules,impact_per_side:0}},
    {strategy:'other'},{basis:'equity'},{receipt:''},{frozenAt:start},{costsVerified:false}]) {
    assert.equal(frozenGap({...ref,...override},paper),null)
  }
})

import test from 'node:test'
import assert from 'node:assert/strict'
import {decode} from './engine.mjs'
import {journals} from './journals.mjs'
import {metrics} from './metrics.mjs'

const H=3600000, HALF=H/2, cursor=Date.UTC(2026,11,30), now=cursor+1000
const entry=cursor-4*H, exit=cursor-H
const rules={prior_bars:48,bar_minutes:30,stop_pct:2,target_pct:6,max_hold_hours:24,
  initial_usdt:1000,stake_usdt:100,fee_per_side:0.0008,impact_per_side:0.0005,
  entry:'close strictly outside previous channel; modeled next bar open',
  exit:'opposing breakout, 24 hours, 2% stop or 6% target; stop first on double touch',
  funding:'OKX realized rate multiplied by confirmed 1m opening mark',
  mode:'post-admission completed-candle model, including scheduler catch-up; no quote fills'}

function short() {
  const fill=101*1.0003,qty=5/(fill-100+0.0005*(100+fill))
  const fees=qty*0.0005*(100+fill),funding=0.25,net=-5+funding
  const control={entryBar:entry,exitBar:exit,entry:100,exit:fill,fees,funding,net,unverifiedFundingHours:[]}
  const trade={...control,entryObservedAt:entry+H,exitObservedAt:exit+H,
    fees:{compound:fees,fixed:fees},funding:{compound:funding,fixed:funding},net:{compound:net,fixed:net}}
  const pair={entryBar:entry,entryObservedAt:entry+H,entry:100,qty,remainingQty:0,initialStop:101,
    targetClose:99,partialPending:false,unverifiedFundingHours:[],fundingComplete:true,
    fundingCompleteSoFar:true,controlOpenNet:0,challengerOpenNet:0,control,
    legs:[{bar:exit,observedAt:exit+H,qty,fees,net,funding,fill,reason:'stop',fundingComplete:true}],
    challengerRealizedNet:net,pairedNetDifference:0}
  const shortExitComparison={version:1,start:1796310000000,
    basis:'paired modeled exits at primary short compound quantity',
    policy:{riskMultipleAtClose:1,closeFractionAtNextOpen:0.5,remainderStop:'cost-adjusted entry plus existing Chandelier'},
    pairs:[pair],summary:{completedPairs:1,fundingVerifiedPairs:1,verifiedControlNet:net,verifiedChallengerNet:net,verifiedNetDifference:0}}
  return {version:1,phase:'running',instrument:'BTC-USDT-SWAP',start:1795888800000,asOf:cursor,cursor,
    bots:{Short:{trades:[trade],compound:{closed:1,balance:1000+net}}},shortExitComparison}
}

function stop(side,at=entry,until=exit) {
  const impact=side*0.0005,raw=100*(1-side*0.02),fill=raw*(1-impact)
  const fees=0.0008*(100+fill),funding_paid=side*0.1
  const gross=side*(raw-100/(1+impact)),slippage=gross-side*(fill-100)
  return {side,entry_ms:at,exit_bar_ms:until,signal_ms:at,signal_observed_ms:at+10,gate:true,
    entry_receipt_ms:at+HALF,exit_receipt_ms:until+HALF,entry_catchup:false,exit_catchup:false,
    entry_fill:100,exit_fill:fill,reason:'stop',gross,slippage,fees,funding_paid,net:gross-slippage-fees-funding_paid}
}
function breakout(ledger=[stop(1)]) {
  const baseline={trades:ledger.length,ledger}
  for(const key of ['net','fees','slippage','funding_paid'])
    baseline[key]=ledger.reduce((sum,t)=>sum+t[key],0)
  return {schema:1,mode:'forward_paper',instrument:'WLD-USDT-SWAP',orders_placed:false,
    rules:{...rules},start_ms:1797012000000,observed_ms:cursor,next_ms:cursor,
    forward_bars:(cursor-1797012000000)/HALF,catchup_bars:0,accounts:{baseline}}
}
function replay(b=short(),w=breakout(),at=now) {return journals(b,w,decode(b,at),at)}

test('initial stop loss includes impact and fees, but funding is only in realized net',()=>{
  for(const side of [1,-1]) {
    const data=replay(short(),breakout([stop(side)]))
    const b=data.btc[0],w=data.wld[0]
    assert.equal(data.through,cursor)
    assert.equal(b.net,-4.75)
    assert.ok(Math.abs(b.risk-5)<1e-8)
    assert.equal(w.notional,100)
    assert.ok(Math.abs(w.risk-(side===1?2.2073608:2.2126408))<1e-8)
    assert.ok(Math.abs(w.net+w.risk+side*0.1)<1e-8)
    assert.equal(w.entry,entry)
    assert.equal(w.exit,exit)
  }
})

test('retain losses and omit only unclosed bars at the shared boundary',()=>{
  const w=breakout([stop(1),stop(-1,cursor-HALF,cursor-HALF)])
  assert.equal(replay(short(),w).wld.length,2)
  w.next_ms-=HALF
  w.forward_bars--
  w.accounts.baseline=breakout().accounts.baseline
  const x=replay(short(),w)
  assert.equal(x.through,cursor-HALF)
  assert.equal(x.btc.length,0)
  assert.equal(x.wld.length,1)
  assert.ok(x.wld[0].net<0)
})

test('reject stale, future, mismatched and unverified journals as a unit',()=>{
  for(const mutate of [
    (b,w)=>w.observed_ms=now+1,
    (b,w)=>w.next_ms--,
    (b,w)=>w.rules.stop_pct++,
    (b,w)=>w.orders_placed=true,
    (b,w)=>w.accounts.baseline.net+=1,
    (b,w,t)=>t.entry_receipt_ms--,
    (b,w,t)=>t.signal_observed_ms=t.entry_ms-1,
    (b,w,t)=>t.exit_receipt_ms=now+1,
    (b,w,t)=>t.funding_paid=null,
    (b,w,t)=>t.gross+=1,
    (b,w,t)=>t.net=-t.net,
    (b,w,t)=>t.side=0,
    (b,w,t)=>t.reason='target',
    b=>b.bots.Short.compound.balance++,
    b=>b.bots.Short.trades[0].unverifiedFundingHours=[exit],
    b=>b.shortExitComparison.pairs[0].initialStop++
  ]) {
    const b=short(),w=breakout()
    mutate(b,w,w.accounts.baseline.ledger[0])
    assert.throws(()=>replay(b,w))
  }
  assert.throws(()=>replay(short(),breakout(),cursor+3*H))
  assert.doesNotThrow(()=>replay(short(),breakout(),cursor+3*H-1))
  assert.throws(()=>replay(short(),breakout([stop(1),stop(1)])))
})

function closeAt(raw,reason,from=entry) {
  const t=stop(1,from,exit)
  t.reason=reason
  t.exit_fill=raw*0.9995
  t.fees=(100+t.exit_fill)*0.0008
  t.gross=raw-100/1.0005
  t.slippage=t.gross-(t.exit_fill-100)
  t.net=t.exit_fill-100-t.fees-t.funding_paid
  return t
}

test('allow confirmed WLD open reversals even when the new leg closes on its entry bar',()=>{
  const opening=100/0.9995
  const opposite=stop(-1,exit,exit)
  const reversal=breakout([closeAt(opening,'opposing_breakout'),opposite])
  assert.equal(replay(short(),reversal).wld.length,2)
  assert.equal(metrics(short(),reversal,now).quality,'ok')
  for (const [price,reason,at] of [[97,'gap_stop',97],[106,'target',106],[106,'target',107]]) {
    const first=closeAt(price,reason,exit-24*H), second={...opposite}
    // At fixed notional, scale both fills without changing the new leg's USDT results.
    second.entry_fill=at*0.9995
    second.exit_fill*=second.entry_fill/100
    const w=breakout([first,second])
    assert.equal(replay(short(),w).wld.length,2)
    assert.equal(metrics(short(),w,now).quality,'ok')
  }
  for(const invalid of [
    [closeAt(opening,'opposing_breakout'),stop(1,exit,exit)],
    [closeAt(101,'opposing_breakout'),opposite],
    [closeAt(98,'stop'),opposite],
    [closeAt(opening,'time',exit-24*H),opposite],
    [closeAt(opening,'opposing_breakout',exit-24*H-HALF),opposite],
    [closeAt(106,'target'),opposite],
    [closeAt(97,'gap_stop'),opposite],
    [closeAt(opening,'opposing_breakout'),{...opposite,entry_receipt_ms:cursor,exit_receipt_ms:cursor}]
  ]) {
    const w=breakout(invalid)
    assert.throws(()=>replay(short(),w))
    assert.equal(metrics(short(),w,now).quality,'incomplete')
  }
})

test('WLD gap and 24-hour exits respect price and precedence; realized loss may exceed planned risk',()=>{
  const timed=closeAt(100,'time',exit-24*H)
  assert.equal(replay(short(),breakout([timed])).wld.length,1)
  const gap=replay(short(),breakout([closeAt(96,'gap_stop',exit-24*H)])).wld[0]
  assert.ok(gap.net < -gap.risk)
  assert.equal(replay(short(),breakout([closeAt(106,'target',exit-24*H)])).wld.length,1)
  for(const row of [closeAt(100,'time'),closeAt(99,'gap_stop'),closeAt(107,'target'),
        closeAt(98,'stop',exit-24*H),closeAt(106,'target',exit-25*H)])
    assert.throws(()=>replay(short(),breakout([row])))
})

test('BTC exposure ends at the original exit, independently of the paired comparison',()=>{
  const b=short(), t=b.bots.Short.trades[0], pair=b.shortExitComparison.pairs[0]
  t.exitBar=pair.control.exitBar=exit-H
  assert.equal(replay(b).btc[0].exit,exit-H)
})

test('pre-study BTC balance counts toward sizing but is never a matched control',()=>{
  const b=short(),t=b.bots.Short.trades[0],pair=b.shortExitComparison.pairs[0]
  const earlier=b.start+H
  b.bots.Short.trades.unshift({entryBar:earlier,exitBar:earlier,net:{compound:-100}})
  b.bots.Short.compound.closed++
  b.bots.Short.compound.balance=900+t.net.compound*0.9
  pair.qty*=0.9
  pair.challengerRealizedNet*=0.9
  pair.legs[0].qty*=0.9
  for(const key of ['net','fees','funding']) {
    t[key].compound*=0.9
    pair.control[key]*=0.9
    pair.legs[0][key]*=0.9
  }
  const summary=b.shortExitComparison.summary
  summary.verifiedControlNet*=0.9
  summary.verifiedChallengerNet*=0.9
  const rows=replay(b).btc
  assert.equal(rows.length,1)
  assert.ok(Math.abs(rows[0].risk-4.5)<1e-8)
})

test('42-day exit boundary is inclusive and checked against the observation instant',()=>{
  const b=short(),w=breakout(),end=exit+42*24*H
  b.cursor=b.asOf=w.next_ms=w.observed_ms=end
  w.forward_bars=(end-w.start_ms)/HALF
  assert.equal(replay(b,w,end).btc.length,1)
  assert.equal(replay(b,w,end).wld.length,1)
  assert.deepEqual(replay(b,w,end+1),{btc:[],wld:[],through:end})
})

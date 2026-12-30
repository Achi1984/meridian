// Public completed paper settlements only. Keep the original quantities here:
// the allocator, not this adapter, scales by the planned initial-stop loss.
import {openingReversal,sameRules} from './metrics.mjs'

const H=3600000, HALF=H/2
const check=ok=>{if(!ok)throw Error('Unverified allocation journal')}
const positive=n=>Number.isFinite(n)&&n>0
const equal=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-8
const time=(x,low,high)=>Number.isSafeInteger(x)&&x>=low&&x<=high
function cursor(value,observed,step,first,now) {
  check(time(value,first,now)&&value%step===0&&time(observed,value,now)&&now-value<3*H)
}

function shortRows(btc,study) {
  // engine.decode already checks every exit leg, the fixed-risk comparator,
  // verified funding and agreement between the original and paired journals.
  const book=btc.bots.Short
  check(btc.instrument==='BTC-USDT-SWAP'&&btc.start===1795888800000&&
    btc.version===1&&btc.phase==='running'&&study.start===1796310000000&&
    study.through===btc.cursor&&study.total===study.pairs.length&&
    Array.isArray(book.trades)&&book.compound.closed===book.trades.length)
  let balance=1000, first=btc.start, lastReceipt=0
  const rows=[]
  for(const t of book.trades) {
    const {entryBar:entry,exitBar:exit}=t
    check(time(entry,first,btc.cursor-H)&&time(exit,entry,btc.cursor-H)&&
      entry%H===0&&exit%H===0&&Number.isFinite(t.net.compound))
    first=exit+H
    if(entry>=study.start) {
      const pair=study.pairs[rows.length]
      check(pair?.id===entry&&time(pair.closedAt,exit,btc.cursor-H)&&
        time(t.entryObservedAt,Math.max(entry+H,lastReceipt),btc.asOf)&&
        time(t.exitObservedAt,Math.max(exit+H,t.entryObservedAt),btc.asOf)&&
        Array.isArray(t.unverifiedFundingHours)&&t.unverifiedFundingHours.length===0)
      lastReceipt=t.exitObservedAt
      const {control:net,controlFee:fee,riskUSDT:risk,notional}=pair
      const qty=notional/t.entry
      check([risk,notional,t.entry,t.exit,fee,qty].every(positive)&&
        equal(net,t.net.compound)&&equal(fee,t.fees.compound)&&Number.isFinite(t.funding.compound)&&
        equal(fee,0.0005*qty*(t.entry+t.exit))&&equal(net,qty*(t.entry-t.exit)-fee+t.funding.compound)&&
        equal(risk,Math.min(balance*0.005,balance*risk/notional)))
      rows.push({entry,exit,net,fee,risk,notional})
    }
    balance+=t.net.compound
    check(positive(balance))
  }
  check(equal(book.compound.balance,balance)&&rows.length===study.pairs.length)
  return rows
}

function breakoutRows(wld) {
  const account=wld.accounts.baseline
  check(wld.instrument==='WLD-USDT-SWAP'&&wld.schema===1&&wld.mode==='forward_paper'&&
    wld.orders_placed===false&&wld.start_ms===1797012000000&&sameRules(wld.rules)&&
    wld.forward_bars*HALF===wld.next_ms-wld.start_ms&&Number.isSafeInteger(wld.forward_bars)&&
    time(wld.catchup_bars,0,wld.forward_bars)&&Array.isArray(account.ledger)&&
    account.trades===account.ledger.length)
  const {stake_usdt:notional,impact_per_side:impact,fee_per_side:rate,stop_pct,target_pct}=wld.rules
  let prior=null
  const rows=[]
  for(const t of account.ledger) {
    const {entry_ms:entry,exit_bar_ms:exit,entry_fill:open,exit_fill:fill,side:s,fees:fee,net}=t
    check(time(entry,wld.start_ms,wld.next_ms-HALF)&&time(exit,entry,wld.next_ms-HALF)&&
      entry%HALF===0&&exit%HALF===0&&exit-entry<=24*H&&t.signal_ms===entry&&t.gate===true&&
      time(t.signal_observed_ms,entry,t.entry_receipt_ms)&&
      time(t.entry_receipt_ms,entry+HALF,wld.observed_ms)&&
      time(t.exit_receipt_ms,Math.max(exit+HALF,t.entry_receipt_ms),wld.observed_ms)&&
      t.entry_catchup===(entry+2*HALF<=t.entry_receipt_ms)&&
      t.exit_catchup===(exit+2*HALF<=t.exit_receipt_ms))
    // A reversal can close the old trade and enter its opposite on one open.
    if(prior)check(t.entry_receipt_ms>=prior.exit_receipt_ms&&
      (entry>prior.exit_bar_ms||openingReversal(prior,t)))
    prior=t
    check([1,-1].includes(s)&&[open,fill,fee,t.slippage].every(positive)&&
      Number.isFinite(t.funding_paid)&&Number.isFinite(t.gross))
    const qty=notional/open, raw=fill/(1-s*impact)
    const stop=open*(1-s*stop_pct/100), target=open*(1+s*target_pct/100)
    const stopFill=stop*(1-s*impact)
    // The WLD stop is set from the impacted entry fill. Charge exit impact
    // and both fees, without using any funding realized after entry for risk.
    const risk=qty*(s*(open-stopFill)+rate*(open+stopFill))
    check(positive(risk)&&equal(fee,qty*rate*(open+fill))&&
      equal(t.gross,s*qty*(raw-open/(1+s*impact)))&&
      equal(net,s*qty*(fill-open)-fee-t.funding_paid)&&equal(net,t.gross-t.slippage-fee-t.funding_paid))
    switch(t.reason) {
      case 'stop': check(equal(raw,stop)&&exit-entry<24*H); break
      case 'gap_stop': check(exit>entry&&s*(raw-stop)<=1e-8); break
      case 'target': check(equal(raw,target)); break
      case 'time': check(exit-entry===24*H&&s*(raw-stop)>0&&s*(target-raw)>0); break
      case 'opposing_breakout': check(exit>entry&&s*(raw-stop)>0&&s*(target-raw)>0); break
      default: throw Error('Unknown WLD exit')
    }
    rows.push({entry,exit,net,fee,risk,notional})
  }
  for(const key of ['net','fees','slippage','funding_paid'])
    check(equal(account[key],account.ledger.reduce((sum,t)=>sum+t[key],0)))
  return rows
}

export function journals(btc,wld,study,now) {
  check(Number.isSafeInteger(now)&&study!=null)
  cursor(btc.cursor,btc.asOf,H,btc.start,now)
  cursor(wld.next_ms,wld.observed_ms,HALF,wld.start_ms,now)
  const through=Math.min(btc.cursor,wld.next_ms)
  const select=(rows,step)=>rows.filter(t=>t.exit>=now-42*24*H&&t.exit+step<=through)
  return {btc:select(shortRows(btc,study),H),wld:select(breakoutRows(wld),HALF),through}
}

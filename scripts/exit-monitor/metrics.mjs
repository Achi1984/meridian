// Diagnostics on completed paper trades only. No account or sizing changes.
const HOUR = 3600000, DAY = 24 * HOUR, EPS = 1e-8
const empty = () => ({quality:'incomplete', commonLossDays:null, simultaneousPairs:null,
  budget:'unavailable', backtest:'unavailable', gapPP:null})
const check = ok => { if (!ok) throw Error('unverified paper journal') }
const close = (x,y) => Number.isFinite(x) && Number.isFinite(y) && Math.abs(x-y) <= EPS
const validTime = (x,a,b) => Number.isSafeInteger(x) && x >= a && x <= b
const amount = x => Number.isFinite(x) && x > 0
const sum = (rows,key) => rows.reduce((a,t)=>a+t[key],0)
const rules = Object.freeze({
  prior_bars:48,bar_minutes:30,stop_pct:2,target_pct:6,max_hold_hours:24,
  initial_usdt:1000,stake_usdt:100,fee_per_side:0.0008,impact_per_side:0.0005,
  entry:'close strictly outside previous channel; modeled next bar open',
  exit:'opposing breakout, 24 hours, 2% stop or 6% target; stop first on double touch',
  funding:'OKX realized rate multiplied by confirmed 1m opening mark',
  mode:'post-admission completed-candle model, including scheduler catch-up; no quote fills'
})
export const sameRules = r => r && Object.keys(r).length === Object.keys(rules).length &&
  Object.keys(rules).every(k=>r[k]===rules[k])

// Only code-reviewed references can go here. No reference is taken from a live
// report. The historical gate replay has no matching forward period.
const reviewed = Object.freeze([])
export function frozenGap(ref, {start,end,opening,net}) {
  if (!ref || ref.strategy !== 'WLD-USDT-SWAP/baseline/v1' || !sameRules(ref.rules) ||
      ref.basis !== 'closed-exit-bar-UTC' || ref.start !== start || ref.end !== end ||
      !validTime(start,1,Number.MAX_SAFE_INTEGER) || start%DAY || end-start!==14*DAY ||
      !validTime(ref.frozenAt,1,start-1) || !validTime(ref.completedAt,end,Number.MAX_SAFE_INTEGER) ||
      typeof ref.receipt !== 'string' || !/^[0-9a-f]{64}$/.test(ref.receipt) ||
      !amount(opening) || ref.opening !== opening || !Number.isFinite(ref.net) ||
      !Number.isFinite(net) || ref.costsVerified!==true) return null
  const gap = 100*(net-ref.net)/opening
  return Number.isFinite(gap) ? gap : null
}

// Book.process can close on the open and enter the opposite side on that
// same open. Both fills then carry the same impact sign. A gapped target
// fills at its target, so the fresh entry can be beyond the old exit.
export function openingReversal(old,t) {
  if(!old||t.entry_ms!==old.exit_bar_ms||t.entry_ms<=old.entry_ms||
     t.entry_ms-old.entry_ms>rules.max_hold_hours*HOUR||
     old.signal_ms!==old.entry_ms||old.gate!==true||
     t.signal_ms!==t.entry_ms||t.gate!==true||old.side!==-t.side||
     t.entry_receipt_ms!==old.exit_receipt_ms||
     !validTime(t.signal_observed_ms,t.entry_ms,t.entry_receipt_ms))return false
  const side=old.side, factor=1-side*rules.impact_per_side
  const stop=old.entry_fill*(1-side*rules.stop_pct/100)*factor
  const target=old.entry_fill*(1+side*rules.target_pct/100)*factor
  if(old.reason==='target')return close(old.exit_fill,target)&&side*(t.entry_fill-target)>=-EPS
  if(!close(t.entry_fill,old.exit_fill))return false
  if(old.reason==='gap_stop')return side*(old.exit_fill-stop)<=EPS
  return old.reason==='opposing_breakout'&&side*(old.exit_fill-stop)>0&&side*(target-old.exit_fill)>0
}

function windowed(rows, started, through, observed, step, start, end, kind) {
  let prev = started-step, prior = null
  const selected = []
  for (const t of rows) {
    const b = kind==='btc'
    const entry = b ? t.entryBar : t.entry_ms, exit = b ? t.exitBar : t.exit_bar_ms
    const receipt = b ? t.entryObservedAt : t.entry_receipt_ms
    const booked = b ? t.exitObservedAt : t.exit_receipt_ms
    const reversal = !b && openingReversal(prior,t)
    check(validTime(entry,reversal?prev:prev+step,through-step) && validTime(exit,entry,through-step) &&
          entry%step===0 && exit%step===0)
    prev=exit
    prior=t
    if (b && (exit<start || exit>=end)) continue
    check(validTime(receipt,entry+step,observed) && validTime(booked,Math.max(receipt,exit+step),observed))
    const net = b ? t.net.compound : t.net
    if (b) {
      check(Array.isArray(t.unverifiedFundingHours) && t.unverifiedFundingHours.length===0 &&
            [t.entry,t.exit,t.fees.compound].every(amount) && Number.isFinite(t.funding.compound))
      const q = t.fees.compound/(0.0005*(t.entry+t.exit))
      check(close(net,q*(t.entry-t.exit)-t.fees.compound+t.funding.compound))
    } else {
      check([1,-1].includes(t.side) && [t.entry_fill,t.exit_fill,t.fees,t.slippage].every(amount) &&
            [t.gross,t.funding_paid].every(Number.isFinite))
      const q = rules.stake_usdt/t.entry_fill, s=t.side, impact=s*rules.impact_per_side
      const gross = s*q*(t.exit_fill/(1-impact)-t.entry_fill/(1+impact))
      check(close(t.gross,gross) && close(t.fees,q*rules.fee_per_side*(t.entry_fill+t.exit_fill)) &&
            close(net,s*q*(t.exit_fill-t.entry_fill)-t.fees-t.funding_paid) &&
            close(net,gross-t.slippage-t.fees-t.funding_paid))
    }
    if (exit>=start && exit<end) selected.push({entry,exit,net})
  }
  check(selected.length>0)
  return selected
}

export function metrics(btc,wld,now) {
  try {
    check(Number.isSafeInteger(now))
    const end=Math.floor(now/DAY)*DAY, start=end-14*DAY
    const b=btc.bots.Short, w=wld.accounts.baseline
    check(btc.instrument==='BTC-USDT-SWAP' && btc.version===1 && btc.phase==='running' &&
          btc.start===1795888800000 && Array.isArray(b.trades) && b.compound.closed===b.trades.length &&
          b.trades.every(t=>Number.isFinite(t.net.compound)) &&
          close(b.compound.balance,1000+b.trades.reduce((a,t)=>a+t.net.compound,0)))
    check(wld.instrument==='WLD-USDT-SWAP' && wld.schema===1 && wld.mode==='forward_paper' &&
          wld.orders_placed===false && wld.start_ms===1797012000000 && sameRules(wld.rules) &&
          Array.isArray(w.ledger) && w.trades===w.ledger.length &&
          ['net','fees','slippage','funding_paid'].every(k=>close(w[k],sum(w.ledger,k))))
    for(const [first,through,observed,step] of [[btc.start,btc.cursor,btc.asOf,HOUR],
        [wld.start_ms,wld.next_ms,wld.observed_ms,HOUR/2]]) {
      check(first<=start && validTime(through,end,now) && through%step===0 &&
            validTime(observed,through,now) && now-through<DAY)
    }
    const a=windowed(b.trades,btc.start,btc.cursor,btc.asOf,HOUR,start,end,'btc')
    const c=windowed(w.ledger,wld.start_ms,wld.next_ms,wld.observed_ms,HOUR/2,start,end,'wld')
    const losses = rows => {
      const daily=Array(14).fill(0)
      for (const t of rows) daily[Math.floor((t.exit-start)/DAY)]+=t.net
      check(daily.every(Number.isFinite))
      return daily.map(n=>n < -EPS)
    }
    const left=losses(a),right=losses(c)
    const commonLossDays=left.filter((loss,i)=>loss && right[i]).length
    // Conservative lower bound. Never infer intrabar exposure or use open positions.
    let simultaneousPairs=0
    for (const x of a) for (const y of c)
      if (Math.max(start,x.entry,y.entry)<Math.min(x.exit,y.exit)) simultaneousPairs++
    const opening=1000+sum(w.ledger.filter(t=>t.exit_bar_ms<start),'net')
    const matches=reviewed.filter(r=>r.start===start && r.end===end && r.completedAt<=now)
    const gapPP=matches.length===1 ? frozenGap(matches[0],{start,end,opening,net:sum(c,'net')}) : null
    return {quality:'ok',commonLossDays,simultaneousPairs,
      budget:commonLossDays || simultaneousPairs ? 'shared_cap':'hold',
      backtest:gapPP===null ? 'unavailable':'matched',gapPP}
  } catch { return empty() }
}

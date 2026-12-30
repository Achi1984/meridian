// Read-only allocation of *planned stop risk* for future paper entries.
// No optimizer, account access, selection of historical winners or order API.
const H=3600000, D=24*H, EPS=1e-8
const phases=['bull','bear','sideways'], names=['btc','wld']
const weights={sample:0,loss:0,cost:0,phase:0,decline:25,cap:25,eligible:50}
const check=ok=>{if(!ok)throw Error('Invalid portfolio observation')}
const finite=Number.isFinite, stamp=Number.isSafeInteger
const sum=xs=>xs.reduce((a,b)=>a+b,0)
const mean=xs=>xs.length?sum(xs)/xs.length:null
const current=(r,at)=>r.at<at && at-r.at<2*H && at-r.portfolio.through<3*H

function validateReceipt(x) {
  const p=x.portfolio
  if(p==null)return
  check(p.version===1&&stamp(p.through)&&p.through>0&&p.through<=x.at&&
    x.at-p.through<3*H&&phases.includes(x.phase)&&['basis','partial'].includes(x.choice)&&
    typeof p.capped==='boolean'&&p.reserve===100-p.btc-p.wld)
  for(const name of names) {
    const reason=p[name+'Reason']
    check(typeof reason==='string'&&Object.hasOwn(weights,reason)&&p[name]===weights[reason]&&
      (!p.capped||p[name]<=25)&&(reason!=='cap'||p.capped))
  }
}

function describe(rows,split) {
  const older=rows.filter(t=>t.exit<split), recent=rows.filter(t=>t.exit>=split)
  let equity=0, peak=0, dd=0
  for(const t of rows) {
    equity+=t.r
    peak=Math.max(peak,equity)
    dd=Math.max(dd,peak-equity)
  }
  const normal=xs=>mean(xs.map(t=>t.r))
  const stressed=xs=>mean(xs.map(t=>t.double))
  const s={older:older.length,recent:recent.length,olderMean:normal(older),recentMean:normal(recent),
    mean:normal(rows),stress:stressed(rows),recentStress:stressed(recent),drawdown:rows.length?dd:null}
  check(Object.values(s).every(v=>v===null||finite(v)))
  return s
}

function reason(s,stable,capped) {
  if(s.older<3||s.recent<3||s.older+s.recent<10)return 'sample'
  if(!stable)return 'phase'
  if(s.mean<=EPS||s.recentMean<=EPS)return 'loss'
  if(s.stress<=EPS||s.recentStress<=EPS)return 'cost'
  if(s.olderMean>0&&s.recentMean<s.olderMean/2)return 'decline'
  return capped?'cap':'eligible'
}

// Count common losses on UTC exit dates. Include the current partial day
// and consider overlap of the entire exit bars, not just their start times.
function shared({btc,wld},at) {
  const start=Math.floor(at/D)*D-14*D
  const days=rows=>{
    const totals=new Map()
    for(const t of rows)if(t.exit>=start) {
      const day=Math.floor(t.exit/D)
      totals.set(day,(totals.get(day)??0)+t.net)
    }
    return totals
  }
  const left=days(btc),right=days(wld)
  let commonLossDays=0,overlaps=0
  for(const [day,v] of left)if(v < -EPS && right.get(day) < -EPS)commonLossDays++
  for(const a of btc)for(const b of wld)
    if(Math.max(start,a.entry,b.entry)<Math.min(a.exit+H,b.exit+H/2))overlaps++
  return {commonLossDays,overlaps,capped:commonLossDays>0||overlaps>0}
}

function evaluate(rows,log,first,step) {
  let i=0, skipped=0
  const trades=[]
  for(const t of rows) {
    if(t.entry<=first)continue
    while(i<log.length && log[i].at<t.entry)i++
    const x=log[i-1]
    if(!x?.portfolio||!current(x,t.entry)){skipped++;continue}
    const r=t.net/t.risk, double=(t.net-t.fee)/t.risk
    check([r,double,t.notional,t.risk,t.fee].every(finite)&&t.risk>0&&t.notional>0&&t.fee>0)
    trades.push({...t,r,double,phase:x.phase,receipt:x.portfolio,closed:t.exit+step})
  }
  return {trades,skipped}
}

// Reserve 500 per strategy. Both paths use the same affordable 50% unit,
// capped by the smallest realized balance including both fee-stress paths.
// A smaller weight may never enlarge the other sleeve. Never size from future exits.
function compare(sleeves) {
  const events=new Map()
  let count=0
  for(const name of names) {
    const balances=[500,500,500,500]
    for(const t of sleeves[name].trades) {
      const unit=Math.min(2.5/t.risk,Math.min(500,...balances)/t.notional)
      const normal=t.net*unit, stress=(t.net-t.fee)*unit, share=t.receipt[name]/50
      const changes=[normal*share,stress*share,normal,stress]
      const delta=events.get(t.closed)??[0,0,0,0]
      changes.forEach((v,i)=>{
        balances[i]+=v
        check(finite(balances[i])&&balances[i]>0)
        delta[i]+=v
      })
      events.set(t.closed,delta)
      count++
    }
  }
  if(!count)return null
  const balances=[1000,1000,1000,1000], peaks=[1000,1000,1000,1000], dd=[0,0,0,0]
  for(const time of [...events.keys()].sort((a,b)=>a-b)) {
    events.get(time).forEach((v,i)=>{
      balances[i]+=v
      peaks[i]=Math.max(peaks[i],balances[i])
      dd[i]=Math.max(dd[i],100*(peaks[i]-balances[i])/peaks[i])
    })
  }
  const [net,stress,equalNet,equalStress]=balances.map(n=>(n-1000)/10)
  return {count,net,stress,equalNet,equalStress,drawdown:dd[0],equalDrawdown:dd[2]}
}

export function allocate({report:r,log},journals) {
  const at=r.at, last=log.at(-1), through=journals.through
  check(last.at===at&&last.phase===r.phase&&last.choice===r.choice&&last.portfolio==null&&
    stamp(through)&&through<=r.through&&at-through<3*H&&phases.includes(r.phase)&&
    r.choice!=='paused'&&r.metrics?.quality==='ok'&&['hold','shared_cap'].includes(r.metrics.budget)&&
    ['pending','changed','stable'].includes(r.adaptive?.state))
  for(const x of log)validateReceipt(x)
  const first=log.find(x=>x.portfolio)?.at??at
  const risk=shared(journals,at)
  risk.capped ||= r.metrics.budget==='shared_cap'
  const p={version:1,through,...risk,reserve:100,skipped:0}
  const receipt={version:1,through,capped:p.capped}, sleeves={}
  for(const name of names) {
    const rows=evaluate(journals[name],log,first,name==='btc'?H:H/2)
    sleeves[name]=rows
    p.skipped+=rows.skipped
    const s={}
    for(const phase of phases)s[phase]=describe(rows.trades.filter(t=>t.phase===phase),at-21*D)
    s.reason=reason(s[r.phase],r.adaptive.state==='stable',p.capped)
    s.weight=weights[s.reason]
    p[name]=s
    receipt[name]=s.weight
    receipt[name+'Reason']=s.reason
    p.reserve-=s.weight
  }
  receipt.reserve=p.reserve
  p.comparison=compare(sleeves)
  validateReceipt({...last,portfolio:receipt})
  last.portfolio=receipt
  return p
}

// A valid all-reserve allocation is operationally healthy. Missing data is not.
export function portfolioHealthy(r,log,now) {
  try {
    const p=r.portfolio,x=log.at(-1),q=x.portfolio
    const count=v=>stamp(v)&&v>=0&&v<=100000
    check(p.version===1&&q.version===1&&stamp(now)&&now>=r.at&&now-r.at<2*H&&
      x.at===r.at&&x.phase===r.phase&&x.choice===r.choice&&
      p.through===q.through&&p.through<=r.through&&now-p.through<3*H&&
      count(p.skipped)&&count(p.overlaps)&&count(p.commonLossDays)&&p.commonLossDays<=15&&
      p.capped===q.capped&&p.reserve===q.reserve&&r.metrics.quality==='ok'&&
      ['shared_cap','hold'].includes(r.metrics.budget)&&
      p.capped===(!!(p.overlaps||p.commonLossDays)||r.metrics.budget==='shared_cap'))
    for(const entry of log)validateReceipt(entry)
    let total=0
    for(const name of names) {
      const row=p[name]
      check(row.weight===q[name]&&row.reason===q[name+'Reason']&&
        row.reason===reason(row[r.phase],r.adaptive.state==='stable',p.capped))
      for(const phase of phases) {
        const s=row[phase], n=s.older+s.recent
        check(count(s.older)&&count(s.recent)&&
          (s.older?finite(s.olderMean):s.olderMean===null)&&
          (s.recent?finite(s.recentMean)&&finite(s.recentStress)&&s.recentStress<=s.recentMean+EPS:
            s.recentMean===null&&s.recentStress===null)&&
          (n?[s.mean,s.stress,s.drawdown].every(finite)&&s.drawdown>=0&&s.stress<=s.mean+EPS&&
            Math.abs(s.mean-(s.older*s.olderMean+s.recent*s.recentMean)/n)<=EPS:
            [s.mean,s.stress,s.drawdown].every(v=>v===null)))
        total+=n
      }
    }
    const c=p.comparison
    return total===0?c===null:!!c&&c.count===total&&
      [c.net,c.equalNet,c.stress,c.equalStress].every(v=>finite(v)&&v>-100)&&
      c.stress<=c.net+EPS&&c.equalStress<=c.equalNet+EPS&&
      [c.drawdown,c.equalDrawdown].every(v=>finite(v)&&v>=0&&v<=100)
  } catch {return false}
}

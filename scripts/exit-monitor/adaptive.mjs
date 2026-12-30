// Prospective, separate allocation experiment for the BTC short exit pair.
// No forecast, exchange interface or change to the original decision.
const H=3600000, D=24*H
const known=p=>['bull','sideways','bear'].includes(p)
function check(r){
  if(!Object.hasOwn(r,'weight'))return
  if(![0,25].includes(r.weight)||!Number.isSafeInteger(r.day)||r.day%D!==0||
     r.day>r.at||(r.day!==0&&r.at-r.day>=2*D)||
     (r.weight!==0&&(!known(r.phase)||r.choice!=='partial'||r.reason!=='qualified'||!r.day)))
    throw Error('Invalid simulation receipt')
}
export function attach(snapshot,study,day){
  const {report:r,log}=snapshot
  const last=log.at(-1), at=r.at
  for(const old of log) check(old)
  last.day=known(r.phase)?day:0
  last.weight=0
  check(last)
  if(last.day && log.slice(0,-1).some(x=>x.day>last.day || (x.day===last.day && x.phase!==r.phase)))
    throw Error('Contradictory phase timeline')
  const prior=log.slice(0,-1).reverse().find(x=>x.day&&x.day<last.day)
  const previous=prior&&prior.day===last.day-D&&known(prior.phase)?prior.phase:null
  const state=!last.day||!previous?'pending':previous===r.phase?'stable':'changed'
  const a={version:1,state,previous,weight:null,entries:0,winScore:null,base:null,trial:null,
    mixed:null,reference:null,drawdown:null,stress:null,settled:0}
  r.adaptive=a
  if(!study||r.choice==='paused'||!known(r.phase)||!last.day)return
  let i=0,wins=0,base=0,trial=0,extra=0,control=0,mixed=0,stress=0,peak=1000,dd=0
  const rows=study.pairs.filter(p=>p.closedAt>=at-42*D&&p.closedAt<study.through)
  for(const p of rows){
    while(i<log.length&&log[i].at<p.id)i++
    const x=log[i-1]
    if(!x||!Object.hasOwn(x,'weight')||x.choice==='paused'||!known(x.phase)||p.id-x.at>=2*H)continue
    const scale=5/p.riskUSDT
    const b=p.control*scale,t=p.trial*scale
    const w=x.weight/100
    if(![b,t,p.controlFee,p.trialFee,p.notional].every(Number.isFinite)||
        !(scale>0&&p.notional>0&&p.notional*scale<=Math.min(1000+mixed,1000+control,1000+stress)))
      throw Error('Unusable matched pair')
    control+=b
    mixed+=b*(1-w)+t*w
    stress+=(p.control-p.controlFee)*scale*(1-w)+(p.trial-p.trialFee)*scale*w
    if(Math.min(control,mixed,stress)<=-1000)throw Error('Simulation stopped')
    peak=Math.max(peak,1000+mixed)
    dd=Math.max(dd,100*(peak-(1000+mixed))/peak)
    a.settled++
    if(x.phase!==r.phase)continue
    a.entries++
    base+=b;trial+=t
    if(b>0)wins++
    extra+=scale*((p.trial-p.trialFee)-(p.control-p.controlFee))
  }
  if(a.settled)Object.assign(a,{mixed:mixed/10,reference:control/10,drawdown:dd,stress:stress/10})
  if(a.entries)Object.assign(a,{base:base/10,trial:trial/10,
    winScore:a.entries>=10?(wins+2)/(a.entries+4):null})
  // Entry quality describes the baseline. The exit decision uses paired differences only.
  if(r.choice==='partial'&&state==='stable'&&a.entries>=10&&trial>Math.max(base,0)&&extra>0&&
     r.metrics?.quality==='ok'&&['shared_cap','hold'].includes(r.metrics.budget))last.weight=25
  a.weight=last.weight
}

export function healthy(report,log,now){
  const x=Array.isArray(log)?log.at(-1):null
  if(!x||!report||report.version!==1||report.mode!=='shadow'||report.adaptive?.version!==1||
    !Number.isSafeInteger(report.at)||!Number.isSafeInteger(report.through)||
    report.at>now||now-report.at>=2*H||report.through>report.at||now-report.through>=3*H||
    !known(report.phase)||!['basis','partial'].includes(x.choice)||!x.day||
    ![0,25].includes(x.weight)||x.weight!==report.adaptive.weight||
    !['at','choice','phase','reason'].every(k=>x[k]===report[k]))return false
  const a=report.adaptive
  if(report.metrics?.quality!=='ok'||!['shared_cap','hold'].includes(report.metrics.budget)||
     !['stable','pending','changed'].includes(a.state)||
     (a.state==='pending'?a.previous!==null:(!known(a.previous)||(a.state==='stable')!==(a.previous===report.phase)))||
     !Number.isSafeInteger(a.entries)||!Number.isSafeInteger(a.settled)||a.entries<0||a.settled<a.entries||
     (a.entries<10?a.winScore!==null:!Number.isFinite(a.winScore)||a.winScore<0||a.winScore>1)||
     ![a.base,a.trial].every(v=>a.entries?Number.isFinite(v):v===null)||
     ![a.mixed,a.reference,a.stress,a.drawdown].every(v=>a.settled?Number.isFinite(v):v===null)||
     (a.settled&&(a.drawdown<0||a.drawdown>100||a.stress>a.mixed+1e-8))||
     (a.weight>0&&(a.entries<10||a.state!=='stable'||a.trial<=Math.max(0,a.base)))||
     (x.choice==='basis'?!['history','coverage','weekly','phase','cost','drawdown'].includes(x.reason):x.reason!=='qualified'))return false
  try {check(x);return true}catch{return false}
}

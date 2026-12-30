import {shortExits} from './adapter.mjs'
const H=3600000, DAY=24*H, WEEK=7*DAY, EPS=1e-8
const stamp=Number.isSafeInteger
const finite=Number.isFinite
const phases=['bear','bull','sideways','unknown']
const rules={paused:['invalid','stale'],basis:['history','coverage','weekly','phase','cost','drawdown'],partial:['qualified']}

export function phaseAt(d,at) {
  const keys=['btc30','ethbtc30','breadth7','beat_btc90']
  if(!d||!stamp(d.day)||d.day%DAY!==0||!stamp(d.fetched)||d.fetched<d.day||
     d.fetched>at||at-d.fetched>=30*H||at-d.day>=48*H||
     d.asof!==new Date(d.day-DAY).toISOString().slice(0,10)||
     !Number.isInteger(d.count)||d.count<25||!finite(d.score)||d.score<0||d.score>100||
     keys.some(k=>!finite(d[k])||typeof d.criteria?.[k]!=='boolean')||
     keys.filter(k=>d.criteria[k]).length!==d.passed||d.watch!==(d.passed===4))return 'unknown'
  if(['neutral','range','sideways'].includes(d.phase))return 'sideways'
  return phases.includes(d.phase)?d.phase:'unknown'
}

export function decode(btc,now) {
  if(btc?.instrument!=='BTC-USDT-SWAP'||btc.version!==1||btc.phase!=='running'||btc.start!==1795888800000||!stamp(btc.asOf)||
    !stamp(btc.cursor)||btc.cursor%H||btc.cursor>btc.asOf||btc.asOf>now) return null
  const study=shortExits(btc,btc.asOf,btc.cursor)
  if(!study||study.total!==study.pairs.length||!study.total)return null
  let last=0
  for(const p of study.pairs.sort((a,b)=>a.id-b.id)){
    if(!finite(p.riskUSDT)||p.riskUSDT<=0||!finite(p.notional)||p.notional<=0||
       !stamp(p.closedAt)||p.closedAt>=study.through||p.id<=last||p.id%H||p.closedAt%H)return null
    last=p.closedAt
  }
  return study
}

// Reports are public paper settlements only. Each cursor and decision is in ms UTC.
function path(rows,stress) {
  let a=1000,b=1000,highA=a,highB=b,ddA=0,ddB=0
  const changes=[]
  for(const {p,partial} of rows){
    const scale=5/p.riskUSDT
    if(!(p.notional*scale>0&&p.notional*scale<=Math.min(a,b)))return null
    const x=(p.control-(stress?p.controlFee:0))*scale
    const y=partial?(p.trial-(stress?p.trialFee:0))*scale:x
    a+=x;b+=y
    if(!finite(a)||!finite(b)||Math.min(a,b)<=0)return null
    highA=Math.max(highA,a); highB=Math.max(highB,b)
    ddA=Math.max(ddA,100*(highA-a)/highA);ddB=Math.max(ddB,100*(highB-b)/highB)
    changes.push((y-x)/10)
  }
  return {control:(a-1000)/10,net:(b-1000)/10,controlDD:ddA,dd:ddB,changes}
}

function validate(log,at){
  let last=0
  if(!Array.isArray(log))throw Error('invalid log')
  for(const r of log){
    if(!stamp(r.at)||r.at<=last||r.at>=at||!phases.includes(r.phase)||
       !Object.hasOwn(rules,r.choice)||!rules[r.choice].includes(r.reason)||
       (r.choice==='partial'&&r.phase==='unknown'))throw Error('invalid or out-of-order decision')
    last=r.at
  }
}

// A decision cannot label earlier entries, even if a report was published late.
// No backfilling after downtime. The latest paused observation also vetoes older ones.
function assign(pairs,log) {
  let i=0
  return pairs.map(p=>{
    while(i<log.length&&log[i].at<p.id)i++
    const r=log[i-1]
    return {p,receipt:r&&r.choice!=='paused'&&p.id-r.at<2*H?r:null}
  })
}
function decide(study,assigned,phase,at) {
  const end=Math.floor(at/DAY)*DAY, start=end-6*WEEK
  if(study.start>start)return 'history'
  if(study.through<end)return 'coverage'
  const rows=assigned.filter(({p})=>p.closedAt>=start&&p.closedAt<end).map(r=>({...r,partial:true}))
  const same=rows.filter(r=>r.receipt?.phase===phase)
  for(const stress of [false,true]){
    const result=path(rows,stress)
    if(!result)return 'invalid'
    const w=Array(6).fill(null)
    let byPhase=0, best=0
    rows.forEach(({p,receipt},i)=>{
      const k=Math.floor((p.closedAt-start)/WEEK)
      w[k]=(w[k]??0)+result.changes[i]
      best=Math.max(best,result.changes[i])
      if(receipt?.phase===phase)byPhase+=result.changes[i]
    })
    if(w.includes(null))return 'coverage'
    if(w.some(x=>x<=EPS))return stress?'cost':'weekly'
    if(result.net<=EPS||result.net-result.control-best<=EPS)return 'cost'
    if(result.dd>result.controlDD+EPS)return 'drawdown'
    if(phase==='unknown'||same.length<3||byPhase<=EPS)return 'phase'
  }
  return 'qualified'
}

export function observe(study,phase,log,at) {
  validate(log,at)
  if(!phases.includes(phase)||!stamp(at))throw Error('bad observation')
  const history=log.filter(r=>at-r.at<180*DAY)
  const report={version:1,mode:'shadow',at,phase,through:study?.through??0,
    since:history.find(r=>r.choice!=='paused')?.at??null,
    pairs:0,switched:0,missed:0,net:null,control:null,dd:null,controlDD:null,stress:null,controlStress:null}
  function finish(reason){
    const choice=reason==='qualified'?'partial':rules.paused.includes(reason)?'paused':'basis'
    if(choice!=='paused'&&report.since===null)report.since=at
    return {report:{...report,choice,reason},log:[...history,{at,phase,choice,reason}]}
  }
  if(!study)return finish('invalid')
  if(study.through>at||at-study.through>=3*H)return finish('stale')
  const assigned=assign(study.pairs,history)
  const reason=decide(study,assigned,phase,at)
  if(reason==='invalid')return finish(reason)
  const later=assigned.filter(r=>report.since!==null&&r.p.id>report.since)
  const rows=later.filter(r=>r.receipt).map(r=>({p:r.p,partial:r.receipt.choice==='partial'}))
  if(rows.length){
    const normal=path(rows,false),double=path(rows,true)
    if(!normal||!double)return finish('invalid')
    const {net,control,dd,controlDD}=normal
    Object.assign(report,{net,control,dd,controlDD,stress:double.net,controlStress:double.control,
        pairs:rows.length,switched:rows.filter(r=>r.partial).length})
  }
  report.missed=later.length-rows.length
  return finish(reason)
}

export function shortExits(d,at,through){
 const study=d.shortExitComparison
 if(study==null)return null
 const check=ok=>{if(!ok)throw Error('BTC exit comparison')}
 const close=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-8
 const positive=x=>Number.isFinite(x)&&x>0
 const clear=hours=>Array.isArray(hours)&&hours.length===0
 const time=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max
 try{
  check(study.version===1&&study.basis==='paired modeled exits at primary short compound quantity'&&
    study.policy.riskMultipleAtClose===1&&study.policy.closeFractionAtNextOpen===0.5&&
    study.policy.remainderStop==='cost-adjusted entry plus existing Chandelier'&&
    study.start===1796310000000&&time(study.start,d.start,through)&&Array.isArray(study.pairs)&&
    study.pairs.length===study.summary.completedPairs)
  const pairs=[],seen=new Set(),journal=new Map()
  for(const t of d.bots.Short.trades){
   check(time(t.entryBar,d.start,t.exitBar)&&!journal.has(t.entryBar))
   journal.set(t.entryBar,t)
  }
  for(const p of study.pairs){
   const c=p.control,t=journal.get(p.entryBar)
   check(time(p.entryBar,study.start,through)&&!seen.has(p.entryBar)&&
     t&&t.exitBar===c.exitBar&&time(c.exitBar,p.entryBar,through)&&
     time(t.exitObservedAt,c.exitBar,at)&&time(p.entryObservedAt,p.entryBar,t.exitObservedAt)&&
     p.entryObservedAt===t.entryObservedAt&&p.partialPending===false&&
     p.entryBar===c.entryBar&&positive(p.entry)&&p.entry===c.entry&&t.entry===p.entry&&
     positive(p.qty)&&p.remainingQty===0&&p.controlOpenNet===0&&p.challengerOpenNet===0&&
     Array.isArray(p.legs)&&[1,2].includes(p.legs.length))
   seen.add(p.entryBar)
   const verified=clear(p.unverifiedFundingHours)&&clear(c.unverifiedFundingHours)&&
     clear(t.unverifiedFundingHours)&&p.legs.every(l=>l.fundingComplete===true)&&p.fundingCompleteSoFar===true
   check(verified===p.fundingComplete)
   if(!verified)continue
   const valid=(l,fill,qty)=>positive(fill)&&positive(qty)&&Number.isFinite(l.fees)&&l.fees>=0&&
     Number.isFinite(l.funding)&&close(l.net,(p.entry-fill)*qty-l.fees+l.funding)
   check(c.exit===t.exit&&valid(c,c.exit,p.qty)&&close(t.net.compound,c.net)&&
     close(t.fees.compound,c.fees)&&close(t.funding.compound,c.funding))
   let trial=0,trialFee=0,priceDelta=0,fundingDelta=-c.funding,last=p.entryBar,observed=p.entryObservedAt
   const partial=p.legs.length===2
   for(const [i,l] of p.legs.entries()){
    check(time(l.bar,last,through)&&time(l.observedAt,Math.max(l.bar,observed),at)&&l.fundingComplete===true&&
      valid(l,l.fill,l.qty)&&close(l.qty,p.qty/p.legs.length)&&
      (l.reason==='partial_next_open')===(partial&&i===0))
    if(partial&&i===0)check(time(p.triggerBar,p.entryBar,l.bar)&&l.bar===p.triggerBar+3600000)
    priceDelta+=(c.exit-l.fill)*l.qty
    fundingDelta+=l.funding
    trial+=l.net; trialFee+=l.fees; last=l.bar; observed=l.observedAt
   }
   check(close(trial,p.challengerRealizedNet)&&close(trial-c.net,p.pairedNetDifference)&&Number.isFinite(trialFee))
   check(close(priceDelta+c.fees-trialFee+fundingDelta,trial-c.net))
   // Match btc_compound_paper fixed sizing. Keep old reports readable if evidence is missing.
   const stopFill=p.initialStop*1.0003
   const risk=(stopFill-p.entry+0.0005*(stopFill+p.entry))*p.qty
   const factor=5/risk
   const matched=positive(p.initialStop)&&p.initialStop>p.entry&&positive(p.targetClose)&&
     close(p.targetClose,2*p.entry-p.initialStop)&&positive(risk)&&
     close(c.fees,(p.entry+c.exit)*p.qty*0.0005)&&
     p.legs.every(l=>close(l.fees,(p.entry+l.fill)*l.qty*0.0005))&&
     close(t.net.fixed,c.net*factor)&&close(t.fees.fixed,c.fees*factor)&&close(t.funding.fixed,c.funding*factor)
   pairs.push({id:p.entryBar,control:c.net,trial,controlFee:c.fees,trialFee,partial,priceDelta,fundingDelta,
     ...(matched?{riskUSDT:risk,notional:p.qty*p.entry,closedAt:Math.max(c.exitBar,last)}:{})})
  }
  // A missing control can invert the result even if the summary reconciles.
  // Wait for the paired exit if a closed primary is still unmatched.
  for(const entry of journal.keys())check(entry<study.start||seen.has(entry))
  if(study.active!=null)check(time(study.active.entryBar,study.start,through)&&!seen.has(study.active.entryBar))
  const summary=study.summary
  const sum=field=>pairs.reduce((a,b)=>a+b[field],0)
  check(pairs.length===summary.fundingVerifiedPairs&&close(sum('control'),summary.verifiedControlNet)&&
    close(sum('trial'),summary.verifiedChallengerNet)&&close(sum('trial')-sum('control'),summary.verifiedNetDifference))
  return {start:study.start,through,total:study.pairs.length,pairs}
 }catch{return null}
}

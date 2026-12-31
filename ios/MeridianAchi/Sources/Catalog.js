const root='https://raw.githubusercontent.com/Achi1984/meridian/'
const paper='btc-entry-quartile-forward btc-direction-forward btc-funding-carry whale-copy-forward wld-breakout-forward meridian-forward meridian-forward-listing okx-demo-d2 btc-regime-hybrid btc-hybrid-short-exception wallet-paper btc-fear-forward btc-grid-paper btc-macd-ema200-forward xrp-confirmation-forward v4-funding-spread-stage-b short-radar fib-demo top100-runner-early emerging-spot-paper okx-rejection-paper okx-demo-pilot okx-swing-demo okx-filter-demo'.split(' ')
const sources={
 exitMonitor:root+'meridian-exit-monitor/report.json',
 barometer:root+'v12-market126/barometer.json',
 'v12-winners140':root+'v12-winners140/report.json',
 'v12-volume176':root+'v12-volume176/Dashboard.md',
 server:'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/paper/overview',
 ...Object.fromEntries(paper.map(x=>[x,root+'paper-dashboard-data/'+x+'.json']))
}
function epoch(x){
 const t=typeof x==='string'?Date.parse(x):typeof x==='number'&&x<1e11?x*1000:x
 if(!Number.isSafeInteger(t)||t<Date.UTC(2020,0)||!Number.isSafeInteger(Date.now())||t>Date.now())throw Error('Zeitgrenze')
 return t
}
const n=v=>Number.isFinite(v)?v:null
const delta=(a,b)=>n(a)!==null&&n(b)!==null?a-b:null
// Do not substitute report times or exit times for missing entry bars.
function entryStamp(value,start,exit){
 return Number.isSafeInteger(value)&&value>=start&&value<=exit?{entryMS:value}:{}
}
function parse(key,d){
 const rows=[]
 let at
 function add(name,net=null,equity=null,unit='USDT',note='',date=at,group='Paper',open=null,closed=null){
  rows.push({id:key+':'+name,name,net:n(net),equity:n(equity),unit,note,at:epoch(date),group,open:n(open),closed:n(closed),key})
 }
 if(key==='v12-volume176'){
 const dates=d.match(/20\d\d-\d\d-\d\d \d\d:\d\d:\d\d UTC/g)
 at=epoch(dates[1].replace(' ','T').replace(' UTC','Z'))
 for(const line of d.split('\n').filter(l=>l.startsWith('| V12.'))){
 const [,name,,equity,net,,,,,open,closed]=line.split('|').map(v=>v.trim())
 add(name,net?+net:null,equity?+equity:null,'USDT','Inkl. Ausstiegsreserve',at,name.includes('Schatten')?'Vergleich':'Paper',open?+open:null,closed?+closed:null)
 }
 }else if(key==='server'){
 if(!d.researchOnly||d.executionImpact!==false)throw Error('Modus')
 at=epoch(d.generatedAt)
 for(const [name,r] of Object.entries({'Basis':d.baseline,'Challenger V2':d.challengerV2,'Challenger V3':d.challengerV3,'Directional V4':d.directionalV4,'Funding Carry':d.status?.fundingCarry,'Funding Carry V2':d.fundingCarryV2})){
 if(!r)continue
 const a=r.account??r
 add(name,delta(a.equity,a.startEquity),a.equity,'USDT',r.lifecycle?.status??'Serverbericht',at,'Server')
 if(['paused','stopped','observing','running','active'].includes(r.lifecycle?.status))
  rows.at(-1).operation=['running','active'].includes(r.lifecycle.status)?'running':r.lifecycle.status
 }
 }else if(key==='v12-winners140'){
 at=epoch(d.as_of_ms)
 for(const r of [...d.accounts,...d.legacy]){
 if(['legacy-Short-compound','legacy-Long-compound'].includes(r.branch))continue
 if(typeof r.branch!=='string')throw Error('Konto')
 const name=r.name||r.branch.replace(/^v12-|^mr-paper-/,'').replaceAll('-',' ').toUpperCase()
 const ok=r.observed_ms!=null
 const archived=['legacy-Long-fixed','v12-maker108','legacy-runner','legacy-baseline','legacy-excludeUsdStablecoins'].includes(r.branch)
 add(name,ok?r.total_net_usdt:null,ok?r.equity_usdt:null,'USDT',[r.version,ok?r.health:'Stand fehlt',...(r.warnings||[])].filter(Boolean).join(' · '),r.observed_ms??at,archived?'Archiv':r.role==='legacy'?'Vergleich':r.role==='forward'?'Forward':'V12',r.open,r.closed)
 // Pinned final observations only. A later report must not inherit a stop.
 const stable=['legacy-baseline','legacy-excludeUsdStablecoins'].includes(r.branch)
 if(stable && r.observed_ms===1798672810937)rows.at(-1).operation='retired'
 else if(ok && r.health==='fresh' && r.source_status==='observing')rows.at(-1).operation='observing'
 else if(ok && r.health==='fresh' && ['paused','stopped'].includes(r.source_status))rows.at(-1).operation=r.source_status
 else if(!ok || r.health!=='fresh')rows.at(-1).operation='gap'
 if(r.role==='paper'&&ok&&d.accounts.includes(r)){
  const row=rows[rows.length-1], base=n(r.initial_usdt)
  const start=r.start_ms==null?null:epoch(r.start_ms)
  const reconciled=base>0&&row.net!==null&&row.equity!==null&&Math.abs(row.equity-base-row.net)<0.01
  Object.assign(row,{initial:base,started:start,version:r.version,reportedCost:n(r.reported_cost_usdt),maxDD:n(r.max_drawdown_pct)})
  if(reconciled&&start!==null&&start<row.at&&r.health==='fresh'&&Number.isInteger(r.closed)&&r.closed>0&&typeof r.family==='string'&&r.family.trim()){
   row.cohort=JSON.stringify([r.family,base,start,row.at])
   row.netPct=100*row.net/base
  }
 }
 }
 const p=d.portfolio
 if(p)add(p.version,p.net,p.equity,'USDT','Eigenständiges virtuelles Portfolio',p.last,'Portfolio')
 }else{
 at=epoch(d.forward?.through??d.through??d.observed_ms??d.asOf??d.generatedUTC??d.generatedAt??d.checkedAt??d.next_ms)
 const each=(o,f)=>Object.entries(o).forEach(([k,r])=>f(k,r))
 const forward=(name,net,eq,note='',open=null,closed=null)=>add(name,net,eq,'USDT',note,at,'Forward',open,closed)
 switch(key){
 case 'btc-entry-quartile-forward':case 'btc-direction-forward':
 each(d.accounts??d.matchedAccounts,(k,r)=>{if(key.includes('direction')&&k!=='directional')return
 forward('BTC '+k,delta(r.equityUSDT,1000),r.equityUSDT,'Fundingmodell',null,r.closed)});break
 case 'btc-funding-carry':each(d.accounts,(k,r)=>add('BTC Carry '+k,r.pnl,r.equity));break
 case 'whale-copy-forward':each(d.summary,(k,r)=>{if(r?.equity!=null)forward('Whale '+k,delta(r.equity,d.books.initialCash),r.equity,'',r.open,r.closed)});break
 case 'wld-breakout-forward':
  each(d.accounts,(k,r)=>{
   forward('WLD '+k,r.total_net,r.equity,'Kerzenmodell · inkl. offener Bewertung',null,r.trades)
   const row=rows.at(-1),pos=r.position
   if(d.mode==='forward_paper' && d.orders_placed===false && d.instrument==='WLD-USDT-SWAP' &&
      d.rules?.bar_minutes===30 && d.observed_ms===at && Number.isSafeInteger(d.forward_bars) &&
      d.forward_bars>0 && Number.isSafeInteger(d.next_ms) && d.next_ms<=at && at-d.next_ms<1800000)
     row.operation='bars'
   if(pos===null)row.open=0
   if(d.instrument==='WLD-USDT-SWAP'&&pos&&[1,-1].includes(pos.side)&&
      [pos.entryFill,pos.quantity,pos.stop,pos.target].every(v=>Number.isFinite(v)&&v>0)&&
      Number.isSafeInteger(pos.entryAt)&&pos.entryAt>=d.start_ms&&pos.entryAt<=at){
    row.open=1
    row.position={side:pos.side===1?'LONG':'SHORT',entry:pos.entryFill,quantity:pos.quantity,
      stop:pos.stop,target:pos.target,at:epoch(pos.entryAt),unrealized:n(r.unrealized_net),catchup:pos.entry_catchup===true}
   }
   if(!Array.isArray(r.ledger))return
   if(d.instrument!==undefined&&d.instrument!=='WLD-USDT-SWAP')throw Error('WLD Instrument')
   const started=epoch(d.start_ms),initial=n(d.rules?.initial_usdt)
   if(!(initial>0)||started>at||r.ledger.length!==r.trades||!Number.isFinite(r.net))throw Error('WLD Journal')
   const trades=r.ledger.map(t=>{
    const exit=epoch(t.exit_bar_ms)
    if(exit<started||exit>at||!Number.isFinite(t.net))throw Error('WLD Zeit')
    const side=d.instrument==='WLD-USDT-SWAP'&&[1,-1].includes(t.side)?(t.side===1?'LONG':'SHORT'):null
    // Either leg can prove catch-up. Only two explicit negatives rule it out.
    const catchup=t.entry_catchup===true||t.exit_catchup===true?true:
      t.entry_catchup===false&&t.exit_catchup===false?false:null
    return {...entryStamp(t.entry_ms,started,exit),at:exit,net:t.net,fee:n(t.fees),funding:delta(0,t.funding_paid),slip:n(t.slippage),side,catchup}
   })
   if(Math.abs(trades.reduce((sum,t)=>sum+t.net,0)-r.net)>0.01)throw Error('WLD Saldo')
   Object.assign(rows[rows.length-1],{initial,started,trades,through:at})
  });break
 case 'meridian-forward':each(d.variants,(k,r)=>add(k+' '+r.label,null,null,'%', 'Einzelmärkte · keine Kontosumme',at,'Forward',null,r.closedTrades));break
 case 'meridian-forward-listing':{
 const r=d.summary
 add('Listing Short',n(r.realizedPctAccount)!=null&&n(r.openPctAccount)!=null?r.realizedPctAccount+r.openPctAccount:null,null,'%','Mit offener Bewertung',at,'Forward',r.open,r.closed);break}
 case 'okx-demo-d2':add('OKX D2',null,d.equityUsd?Number(d.equityUsd):null,'USD','Kontowert',at,'Demo',d.positions.length);break
 case 'btc-regime-hybrid':each(d.forward.accounts,(k,r)=>forward('BTC Regime '+k,delta(r.equity,1000),r.equity,'Fundingmodell',null,r.closed));break
 case 'btc-hybrid-short-exception':each(d.results,(k,r)=>forward('BTC Ausnahme '+k,r.totalNet,null,r.fundingVerified?'':'Funding vorläufig',null,r.closed));break
 case 'wallet-paper':for(const k of ['copy','confirmation'])add('Wallet '+k,null,d[k]?.valuation?.equityBeforeExitFees,'USDT','Vor Ausstiegsgebühren');break
 case 'btc-fear-forward':add('BTC Fear',null,null,'','Beobachtung',at,'Signal');break
 case 'btc-grid-paper':case 'btc-macd-ema200-forward':case 'xrp-confirmation-forward':
 each(d.accounts,(k,r)=>add(key.split('-').slice(0,2).join(' ').toUpperCase()+' '+k,null,r.equity,'USDT',d.observed_ms||d.asOf?'Älterer Teststand':'Zeit der nächsten Kerze',at,'Archiv'));break
 case 'v4-funding-spread-stage-b':add('Funding Spread V4',null,null,'',d.status,at,'Signal');break
 case 'short-radar':add('BTC Volumen · Radar',null,null,'','Marktbeobachtung',at,'Signal');break
 case 'fib-demo':for(const frame of Object.keys(d.frames)){
 const trades=d.paper.filter(t=>t.frame===frame)
 add('FIB '+frame,null,null,'','Paper-Beobachtung',at,'Paper',trades.filter(t=>t.state==='open').length,trades.filter(t=>t.state==='closed').length)}break
 case 'top100-runner-early':{const v=d.portfolio?.liquidationEquityUSDT
 add('Top 100 Early',null,v?Number(v):null,'USDT','Liquidationswert · Vergleichsdaten',at,'Archiv');if(at===1798700513894)rows.at(-1).operation='retired';break}
 case 'emerging-spot-paper':each(d.arms,(k,r)=>add('Spot '+k,delta(r.netEquity,d.initialCashPerArm),r.netEquity,'USDC','',at,'Paper',r.open,r.closed));break
 case 'okx-rejection-paper':for(const k of ['historyFilter','control'])add('OKX '+k,null,d[k].equity,'USDT','Archiv',at,'Archiv',d[k].open,d[k].closed);break
 case 'okx-demo-pilot':case 'okx-swing-demo':case 'okx-filter-demo':add(key,null,null,'',d.action??d.observation?.flatStartSignal??'Demo',at,'Demo',null,d.closed);break
 }
 }
 if(!rows.length||new Set(rows.map(r=>r.id)).size!==rows.length)throw Error('Schema')
 return {at,rows}
}

// An optional diagnostic. Never suppress the core account when a comparison
// is missing or inconsistent. Do not copy raw broker records into Swift.
// These books share a sizing policy, not necessarily the same deployed risk.
// Read only the three synchronized books, never the older sourceLifetime accounts.
function matchedEntries(d){
 try {
  const terms=d.terms, start=terms.start
  const close=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-8
  const empty=x=>Array.isArray(x)&&x.length===0
  if(terms.version!=='btc-directional-close-v1'||terms.engine!=='a4bbe38d2c28fe56760864f7a67b5aff158de9d9'||
    terms.initialCashUSDT!==1000||start!==1796929200000||terms.end!==1799337600000||
    !Number.isSafeInteger(d.through)||d.through<=start||d.through>terms.end||
    !Number.isSafeInteger(d.coveredHours)||d.through-start!==d.coveredHours*3600000||
    d.pendingHours!==0||!empty(d.sourceGaps)||!['observing','final'].includes(d.phase))return null
  return ['original','quartile','directional'].map(id=>{
   const a=d.matchedAccounts[id], trades=d.trades[id]
   if(!Array.isArray(trades)||!trades.length||a.closed!==trades.length||a.openSide!==0||a.openNetUSDT!==0||
      a.fundingVerified!==true||!empty(a.unverifiedFundingHours)||!Number.isFinite(a.maxDrawdown)||
      a.maxDrawdown<0||a.maxDrawdown>1)throw Error('book')
   let last=start-1,net=0,longs=0
   for(const t of trades){
    const value=t.lot.entry*t.lot.qty
    if(!Number.isSafeInteger(t.entryAt)||!Number.isSafeInteger(t.exitAt)||t.entryAt<=last||
       t.exitAt<t.entryAt||t.exitAt>=d.through||![1,-1].includes(t.side)||!Number.isFinite(t.netUSDT)||
       !Number.isFinite(t.lot.entry)||!Number.isFinite(t.lot.qty)||t.lot.entry<=0||t.lot.qty<=0||
       !(value>0&&value<=500+1e-8))throw Error('trade')
    last=t.exitAt
    net+=t.netUSDT
    if(t.side===1)longs++
   }
   if(!close(net,a.realizedNetUSDT)||!close(1000+net,a.equityUSDT))throw Error('net')
   return {id,start,longs,shorts:trades.length-longs,netPercent:net/10,drawdown:100*a.maxDrawdown,
     settlements:trades.map(t=>({entryMS:t.entryAt,at:t.exitAt,side:t.side===1?'LONG':'SHORT',net:t.netUSDT}))}
  })
 }catch{return null}
}

function shortExits(d,at,through){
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

// Treat the optional portfolio as its own trust boundary. Older reports and
// the BTC-only comparison remain readable when the extension is unavailable.
function checkedPortfolio(d) {
 const p=d.portfolio,eps=1e-8,finite=Number.isFinite
 const check=ok=>{if(!ok)throw Error('Portfolio')}
 const count=v=>Number.isSafeInteger(v)&&v>=0&&v<=100000
 const weights={sample:0,loss:0,cost:0,phase:0,decline:25,cap:25,eligible:50}
 if(p==null)return null
 try{
  check(p.version===1&&Number.isSafeInteger(p.through)&&p.through>=Date.UTC(2020,0)&&
    p.through<=d.through&&d.at-p.through<10800000&&d.phase!=='unknown'&&
    d.choice!=='paused'&&d.adaptive?.weight!=null&&d.metrics?.quality==='ok'&&
    ['shared_cap','hold'].includes(d.metrics.budget)&&count(p.skipped)&&count(p.overlaps)&&
    count(p.commonLossDays)&&p.commonLossDays<=15&&
    p.capped===(!!(p.overlaps||p.commonLossDays)||d.metrics.budget==='shared_cap'))
  let total=0
  for(const a of [p.btc,p.wld]){
   for(const name of ['bear','bull','sideways']){
    const s=a[name],n=s.older+s.recent
    check(count(s.older)&&count(s.recent)&&
      (s.older?finite(s.olderMean):s.olderMean===null)&&
      (s.recent?finite(s.recentMean)&&finite(s.recentStress)&&s.recentStress<=s.recentMean+eps:
       s.recentMean===null&&s.recentStress===null)&&
      (n?[s.mean,s.stress,s.drawdown].every(finite)&&s.drawdown>=0&&s.stress<=s.mean+eps&&
       Math.abs(s.mean-(s.older*s.olderMean+s.recent*s.recentMean)/n)<=eps:
       [s.mean,s.stress,s.drawdown].every(v=>v===null)))
    total+=n
   }
   const s=a[d.phase]
   const reason=s.older<3||s.recent<3||s.older+s.recent<10?'sample':
     d.adaptive.state!=='stable'?'phase':s.mean<=eps||s.recentMean<=eps?'loss':
     s.stress<=eps||s.recentStress<=eps?'cost':
     s.olderMean>0&&s.recentMean<s.olderMean/2?'decline':p.capped?'cap':'eligible'
   check(a.reason===reason&&a.weight===weights[reason])
  }
  check(p.reserve===100-p.btc.weight-p.wld.weight)
  const c=p.comparison
  check(total===0?c===null:!!c&&c.count===total&&
   [c.net,c.equalNet,c.stress,c.equalStress].every(v=>finite(v)&&v>-100)&&
   c.stress<=c.net+eps&&c.equalStress<=c.equalNet+eps&&
   [c.drawdown,c.equalDrawdown].every(v=>finite(v)&&v>=0&&v<=100))
  return p
 }catch{return null}
}

// A server-run shadow comparison has no account rows and cannot enter totals.
// Never interpret remote strings as actions or reuse local device decisions.
function exitMonitorReport(d){
 const check=ok=>{if(!ok)throw Error('Serververgleich')}
 const count=x=>Number.isSafeInteger(x)&&x>=0
 const stamp=x=>Number.isSafeInteger(x)&&x>=Date.UTC(2020,0)&&x<=d.at
 const paused=d.choice==='paused'
 check(d.version===1&&d.mode==='shadow'&&stamp(d.at)&&epoch(d.at)===d.at)
 check(stamp(d.through)||(paused&&d.through===0))
 check(d.since===null||stamp(d.since))
 check(['bear','bull','sideways','unknown'].includes(d.phase))
 check(['basis','partial','paused'].includes(d.choice)&&
   ['history','coverage','weekly','cost','drawdown','phase','qualified','stale','invalid'].includes(d.reason))
 check((d.choice==='partial')===(d.reason==='qualified')&&(d.choice!=='partial'||d.phase!=='unknown'))
 check(paused===(d.reason==='invalid'||d.reason==='stale'))
 check(paused?d.missed===0:(stamp(d.since)&&d.at-d.through<10800000))
 check(count(d.pairs)&&count(d.switched)&&d.switched<=d.pairs&&count(d.missed))
 const performance=[d.net,d.control,d.dd,d.controlDD,d.stress,d.controlStress]
 if(d.pairs===0)check(performance.every(v=>v===null))
 else check(!paused&&stamp(d.since)&&d.since<=d.through&&performance.every(Number.isFinite)&&
   d.dd>=0&&d.controlDD>=0&&d.dd<=100&&d.controlDD<=100&&
   d.stress<=d.net+1e-8&&d.controlStress<=d.control+1e-8)
 const m=d.metrics
 if(m!==null){
   check(['ok','incomplete'].includes(m.quality)&&['shared_cap','hold','unavailable'].includes(m.budget))
   check(m.commonLossDays===null||(count(m.commonLossDays)&&m.commonLossDays<=14))
   check(m.simultaneousPairs===null||count(m.simultaneousPairs))
   check(m.quality!=='ok'||(count(m.commonLossDays)&&count(m.simultaneousPairs)))
   check((m.backtest==='unavailable'&&m.gapPP===null)||(m.backtest==='matched'&&Number.isFinite(m.gapPP)))
 }
 const a=d.adaptive
 if(a!=null){
   check(a.version===1&&['pending','stable','changed'].includes(a.state))
   check(a.state==='pending'?a.previous===null:
     ['bear','bull','sideways'].includes(a.previous)&&(a.state==='stable')===(a.previous===d.phase))
   check(count(a.entries)&&count(a.settled)&&a.entries<=a.settled&&a.settled<=d.pairs)
   check(a.entries<10?a.winScore===null:Number.isFinite(a.winScore)&&a.winScore>=0&&a.winScore<=1)
   check([a.base,a.trial].every(x=>a.entries?Number.isFinite(x):x===null))
   check([a.mixed,a.reference,a.stress,a.drawdown].every(x=>a.settled?Number.isFinite(x):x===null))
   check(!a.settled||(a.drawdown>=0&&a.drawdown<=100&&a.stress<=a.mixed+1e-8))
   check(paused||d.phase==='unknown'?a.weight===null&&a.settled===0:[0,25].includes(a.weight))
   if(a.weight===25)check(d.choice==='partial'&&a.entries>=10&&a.state==='stable'&&
     a.trial>Math.max(a.base,0)&&m?.quality==='ok'&&m.budget!=='unavailable')
 }
 d.portfolio=checkedPortfolio(d)
 return {at:d.at,rows:[],exitMonitor:d}
}

// Bundled data adapters only. Remote content is always passed as data.
function decodeReport(key, raw) {
 if(key==='v4-funding-spread-stage-b'&&Date.now()>=Date.UTC(2027,0))throw Error('Geschütztes Fenster')
 const d=key==='v12-volume176'?raw:JSON.parse(raw)
 let output
 if(key==='exitMonitor')return JSON.stringify(exitMonitorReport(d))
 if(key==='barometer'){
  const at=epoch(d.fetched), day=epoch(d.day)
  const date=new Date(day-86400000).toISOString().slice(0,10)
  const keys=['btc30','ethbtc30','breadth7','beat_btc90']
  const checks=keys.map(k=>d.criteria?.[k])
  if(day>at||day%86400000!==0||date!==d.asof||!Number.isInteger(d.count)||d.count<25||
     !Number.isFinite(d.score)||d.score<0||d.score>100||typeof d.phase!=='string'||
     checks.some(x=>typeof x!=='boolean')||checks.filter(Boolean).length!==d.passed||
     typeof d.watch!=='boolean'||d.watch!==(d.passed===4)||
     keys.some(k=>!Number.isFinite(d[k]))||d.beat_btc90<0||d.beat_btc90>100)throw Error('Marktbericht')
  output={at,rows:[],pulse:{day,asof:date,count:d.count,score:d.score,phase:d.phase,checks,
    values:keys.map(k=>d[k]),dominance:d.provider_ms!=null&&epoch(d.provider_ms)<=at?n(d.global_share):null,
    fear:n(d.fear_today)}}
 }else if(key==='compound'){
  const at=epoch(d.asOf), through=epoch(d.cursor)
  if(d.instrument!=='BTC-USDT-SWAP'||through>at||d.start!==1795888800000)throw Error('Schema')
  const rows=['Short','Long'].map(side=>{
   const b=d.bots[side], c=b.compound
   if(!Array.isArray(b.trades)||b.trades.length!==c.closed||![c.equity,c.balance,c.peak].every(Number.isFinite))throw Error('Konto')
   const trades=b.trades.map(t=>{
    if(epoch(t.exitBar)>through||t.exitBar<d.start||!Number.isFinite(t.net.compound))throw Error('Trade')
    return {...entryStamp(t.entryBar,d.start,t.exitBar),at:t.exitBar,net:t.net.compound,fee:n(t.fees?.compound),funding:n(t.funding?.compound),
      side:side.toUpperCase(),catchup:null,uncertain:!Array.isArray(t.unverifiedFundingHours)||t.unverifiedFundingHours.length>0}
   })
   if(Math.abs(trades.reduce((a,t)=>a+t.net,1000)-c.balance)>.02)throw Error('Saldo')
   const gaps=b.trades.filter(x=>x.unverifiedFundingHours?.length).length
   return {id:side,initial:1000,started:d.start,name:'BTC '+side,net:c.balance-1000,equity:c.equity,unit:'USDT',at,group:side==='Long'?'Archiv':'Paper',note:[b.decision?.reason,gaps?('Funding teilweise ungeprüft · '+gaps+' Trades'):''].filter(Boolean).join(' · '),closed:c.closed,open:b.position===null?0:b.position?1:null,peak:c.peak,through,trades}
  })
  output={at,rows,shortExits:shortExits(d,at,through)}
 }else if(key==='cubrik'){
  if(d.account!=='demo')throw Error('Demo')
  const at=epoch(d.asOf)
  output={at,rows:d.agents.map(a=>({id:'cubrik:'+a.key,group:'Demo',name:a.name,net:n(a.realizedUsd),unit:'USD',at,note:'Realisiert · '+(a.status||''),
   scheduleNote:typeof a.status!=='string'?null:/^pausiert\b/i.test(a.status)?'paused':/^aktiv seit\b/i.test(a.status)?'active':null })) }
 }else if(key==='mt'){
  if(d.mode!=='paper')throw Error('Modus')
  const at=epoch(d.asOf)
  output={at,rows:[{id:'mt',name:'MT Multi-Asset',group:'Forward',net:n(d.returnPct),unit:'%',at,note:'Vorwärtstest'}]}
  if(Array.isArray(d.curve)&&d.curve.length>1){
   let previous=0
   output.rows[0].daily=d.curve.map(([day,factor])=>{
    const stamp=epoch(day)
    if(stamp<=previous||stamp>at||new Date(stamp).toISOString().slice(0,10)!==day||!Number.isFinite(factor)||factor<=0)throw Error('MT Verlauf')
    previous=stamp
    return {at:stamp,value:100*(factor-1)}
   })
   output.rows[0].costPct=n(d.costsPct)
  }
 }else if(key==='research'){
  const at=epoch(d.research.as_of)
  if(at>epoch(d.as_of)||epoch(d.as_of)>=Date.UTC(2027,0))throw Error('Archiv')
  output={at,rows:d.research.rows.filter(r=>['forward','holdout','stress'].includes(r.phase)).map(r=>{
   if(typeof r.variant!=='string'||!r.variant.trim())throw Error('Variante')
   const dd=n(r.drawdown)
   return {id:r.phase+':'+r.variant,name:r.variant,net:n(r.net),unit:'USDT',at,group:r.phase,
    withoutBest:n(r.ex_best),maxDD:dd!==null&&dd>=0?n(dd*100):null,
    closed:Number.isSafeInteger(r.trades)&&r.trades>=0?r.trades:null}
  })}
 }else if(key==='watch'){
  const at=epoch(d.asOf)
  if(!Array.isArray(d.alarms)||!Array.isArray(d.notes))throw Error('Alarm')
  output={at,rows:[],messages:[...d.alarms,...d.notes].map(x=>typeof x==='string'?x:JSON.stringify(x)),alarmCount:d.alarms.length}
 }else output=parse(key,d)
 if(key==="btc-direction-forward")output.entryBooks=matchedEntries(d)
 if(output.rows.some(r=>!r.id||!r.name||epoch(r.at)>output.at)||new Set(output.rows.map(r=>r.id)).size!==output.rows.length)throw Error('Zeilen')
 return JSON.stringify(output)
}
function endpoints(now=Date.now()){
 const p= root+'paper-dashboard-data/'
 const paths={...sources,compound:p+'btc-compound-paper.json',cubrik:p+'cubrik-demo-ledger.json',mt:p+'meridian-forward-mt.json',watch:p+'watchdog-status.json',research:root+'v12-data/output/report.json'}
 if(now>=Date.UTC(2027,0)){
  delete paths['v4-funding-spread-stage-b']
  paths.research=root+'685329768cdfce56a16083bd580bb9025520afb5/output/report.json'
 }
 return JSON.stringify(paths)
}

function validManual(value, options){
// Private manual Ledger snapshots. No prices, credentials or user holdings in source.
const plain=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const decimal=x=>typeof x==='string'&&/^(?:0|[1-9]\d{0,15})(?:\.\d{1,18})?$/.test(x)&&Number.isFinite(Number(x));
function validateLedgerManualSnapshot(value,{now=Date.now()}={}){
  if(!plain(value)||value.source!=='USER_MANUAL_SNAPSHOT'||
    typeof value.observedAt!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(value.observedAt))return null;
  const at=Date.parse(value.observedAt);
  if(!Number.isFinite(at)||at<=0||at>now||new Date(at).toISOString()!==value.observedAt||
    !Array.isArray(value.holdings)||!value.holdings.length||value.holdings.length>100)return null;
  const seen=new Set(),holdings=[];
  for(const row of value.holdings){
    if(!plain(row)||typeof row.symbol!=='string'||!/^[A-Z0-9._-]{1,20}$/.test(row.symbol)||seen.has(row.symbol)||
      !decimal(row.quantity))return null;
    seen.add(row.symbol);holdings.push({symbol:row.symbol,quantity:row.quantity});
  }
  return {source:'USER_MANUAL_SNAPSHOT',observedAt:value.observedAt,holdings};
}

 return validateLedgerManualSnapshot(value,options)
}
function validatedHistory(raw, now, trading=[]){
 // Independent display series. Never feed estimated Ledger valuations into account authority or returns.
 if(raw?.version==='WEALTH_USD_V1'){
  if(raw.source!=='POSTGRES_MANUAL_LEDGER_MARKS'||!Array.isArray(raw.points)||raw.points.length>2200)return []
  const rows=[],venue=[]
  let last=0
  for(const p of raw.points){
   if(!Number.isSafeInteger(p?.at)||p.at<=last||p.at<Date.UTC(2020,0)||p.at>now||
      ![p.pionex,p.okx,p.ledger].every(x=>Number.isFinite(x)&&x>=0)||
      !Number.isSafeInteger(p.walletAt)||p.walletAt>p.at||p.at-p.walletAt>=900000||
      !Number.isSafeInteger(p.okxAt)||p.okxAt>p.at||p.at-p.okxAt>=86400000||
      !Number.isSafeInteger(p.ledgerAt)||p.ledgerAt<=0||p.ledgerAt>p.at||
      !Number.isSafeInteger(p.fxAt)||p.fxAt>p.at||p.at-p.fxAt>=180000)return []
   const value=p.pionex+p.okx+p.ledger
   if(!Number.isFinite(value))return []
   last=p.at
   rows.push({at:last,value})
   venue.push({at:last,value:p.pionex})
  }
  trading.push(...venue)
  return rows
 }
// Pure projection of stored complete valuations. No account coverage or live-price claim.
const VERSION='7.64-CANONICAL-PORTFOLIO-HISTORY-V3';
const SOURCE='POSTGRES_CANONICAL_HISTORY';
const MAX_AGE=15*60*1000;
const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const amount=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0;
const epoch=x=>Number.isSafeInteger(x)&&x>0;
function timestamp(value){
  if(epoch(value)&&value<=8640000000000000)return value;
  const m=typeof value==='string'&&/^(\d{4})-(\d{2})-(\d{2})[Tt](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?([Zz]|([+-])(\d{2}):(\d{2}))$/.exec(value);
  if(!m)return null;
  const [y,mo,d,h,mi,se]=m.slice(1,7).map(Number),oh=Number(m[10]||0),om=Number(m[11]||0);
  if(mo<1||mo>12||d<1||d>31||h>23||mi>59||se>59||oh>23||om>59)return null;
  const wall=Date.UTC(y,mo-1,d,h,mi,se,Number((m[7]||'').padEnd(3,'0').slice(0,3))),date=new Date(wall);
  if(date.getUTCFullYear()!==y||date.getUTCMonth()!==mo-1||date.getUTCDate()!==d)return null;
  const time=wall-(m[9]==='-'?-1:1)*(oh*60+om)*60000;
  return epoch(time)&&time<=8640000000000000?time:null;
}
function buildDepotReadModel(snapshot,{now=Date.now()}={}){
  const empty={status:'UNKNOWN',readOnly:true,executionAllowed:false,totalUsd:null,spotUsd:null,
    tradingUsd:null,snapshotAt:null,sourceAt:null,source:null,expiresAt:null,excludedIncompletePoints:0};
  if(!object(snapshot)||!epoch(now)||snapshot.version!==VERSION||snapshot.source!==SOURCE||
    !Array.isArray(snapshot.points)||snapshot.points.length===0||snapshot.points.length>2200)return empty;
  if(!Number.isSafeInteger(snapshot.rawPointCount)||!Number.isSafeInteger(snapshot.excludedIncompletePoints)||
    snapshot.excludedIncompletePoints<0||snapshot.rawPointCount!==snapshot.points.length+snapshot.excludedIncompletePoints||
    snapshot.rawPointCount>2200)return empty;
  // Never silently fall back to an older apparently good point behind invalid newer data.
  let previous=0;
  for(const point of snapshot.points){
    if(!object(point)||!epoch(point.timestamp)||point.timestamp<=previous||point.timestamp>now)return empty;
    previous=point.timestamp;
  }
  const point=snapshot.points.at(-1),s=point.sourceStatus;
  if(![point.totalUsd,point.spotUsd,point.tradingUsd].every(amount)||
    !Number.isFinite(point.spotUsd+point.tradingUsd)||Math.abs(point.totalUsd-point.spotUsd-point.tradingUsd)>1||
    !object(s)||s.spot!=='STRICT_AUTHORITY'||s.trading!=='PIONEX_EQUITY'||s.tradingFresh!==true||
    s.tradingAuthorityVersion!=='PIONEX_FRESH_V1'||typeof s.tradingSource!=='string'||
    !/^[A-Z0-9_]{1,80}$/.test(s.tradingSource)||['MISSING','MISSING_OR_STALE'].includes(s.tradingSource))return empty;
  const sourceTime=timestamp(s.tradingUpdatedAt);
  if(sourceTime===null||sourceTime>point.timestamp||sourceTime>now)return empty;
  const expiresAt=Math.min(point.timestamp,sourceTime)+MAX_AGE;
  if(now>expiresAt)return {...empty,status:'STALE',source:SOURCE};
  return {...empty,status:'FRESH_SNAPSHOT',totalUsd:point.totalUsd,spotUsd:point.spotUsd,
    tradingUsd:point.tradingUsd,snapshotAt:new Date(point.timestamp).toISOString(),
    sourceAt:new Date(sourceTime).toISOString(),source:SOURCE,expiresAt,
    excludedIncompletePoints:snapshot.excludedIncompletePoints};
}

 if(!Array.isArray(raw?.points)||raw.points.length>2200||!Number.isSafeInteger(raw.excludedIncompletePoints)||
    raw.excludedIncompletePoints<0||raw.rawPointCount!==raw.points.length+raw.excludedIncompletePoints||raw.rawPointCount>2200)return []
 const rows=[]
 let last=0
 for(const point of raw.points){
  if(!Number.isSafeInteger(point?.timestamp)||point.timestamp<=last||point.timestamp>now||point.timestamp<Date.UTC(2020,0))return []
  last=point.timestamp
  const projected=buildDepotReadModel({...raw,rawPointCount:1,excludedIncompletePoints:0,points:[point]},{now:last})
  if(projected.status==='FRESH_SNAPSHOT'){
   const flow=point.cumulativeCashflowUsd,adjusted=point.cashflowAdjustedTotalUsd
   const verified=Number.isFinite(flow)&&Number.isFinite(adjusted)&&Math.abs(point.totalUsd-flow-adjusted)<=0.011
   rows.push({at:last,value:projected.totalUsd,...(verified?{flow}:{})})
   trading.push({at:last,value:projected.tradingUsd})
  }
 }
 return rows
}

// M2-D: only derived, typed display values leave the local JS context.
function depotProjection(dashboard, history, tickers, dollar, euro, stamp, month, kDollar, kEuro, kDirect, venueHistory) {
 const now=Date.now()
 function parseOrEmpty(raw){try{return JSON.parse(raw)}catch{return null}}
 function amount(x){
  if(typeof x==='string' && /^(?:0|[1-9]\d*)(?:\.\d+)?$/.test(x))x=Number(x)
  return Number.isFinite(x)&&x>=0?x:null
 }
 function time(x){
  if(typeof x==='string' && /^(?:\d{10}|\d{13})$/.test(x))x=Number(x)
  // Portfolio timestamps only. Report decoding retains its separate UTC ceiling.
  const t=typeof x==='string'?Date.parse(x):typeof x==='number'&&x<1e11?x*1000:x
  return Number.isSafeInteger(t)&&t>=Date.UTC(2020,0)&&t<=now?t:null
 }
 const dashboardBody=parseOrEmpty(dashboard)
 const data=dashboardBody?.private===true?dashboardBody.data:null
 if(!data||typeof data!=='object'||Array.isArray(data))throw Error('Privater Lesezugang fehlt')
 const p=data?.portfolio
 const readAt=time(Number(stamp))
 const quote=raw=>{
  const q=parseOrEmpty(raw),at=time(q?.time),price=amount(q?.price)
  return at&&price>0&&now-at<180000?{price,at}:null
 }
 function kraken(raw,pairs){
  const q=parseOrEmpty(raw)
  if(!Array.isArray(q?.error)||q.error.length!==0||!q.result)return null
  const keys=Object.keys(q.result).filter(k=>k!=='last')
  if(keys.length!==1||!pairs.includes(keys[0]))return null
  const rows=q.result[keys[0]]
  if(!Array.isArray(rows)||!rows.length||rows.length>1000)return null
  const row=rows[rows.length-1]
  if(!Array.isArray(row)||!Number.isFinite(row[2]))return null
  const at=time(Math.floor(row[2]*1000)),price=amount(row[0])
  return at&&price>0&&now-at<180000?{price,at}:null
 }
 const primaryUSD=quote(dollar),primaryEUR=quote(euro)
 const usd=primaryUSD??kraken(kDollar,['USDTZUSD','USDTUSD'])
 const eur=primaryEUR??kraken(kEuro,['USDTZEUR','USDTEUR'])
 const direct=kraken(kDirect,['ZEURZUSD','EURUSD'])
 const cross=usd&&eur&&Math.abs(usd.at-eur.at)<120000
 const useDirect=direct&&!(primaryUSD&&primaryEUR&&cross)
 const fx=useDirect?1/direct.price:cross?eur.price/usd.price:null
 const result={accounts:[],history:[],holdings:[],fx,fxUntil:fx?(useDirect?direct.at:Math.min(usd.at,eur.at))+180000:null}
 result.usdSource=primaryUSD?'Coinbase':usd?'Kraken':null
 result.fxSource=useDirect?'Kraken · EUR/USD':!fx?null:primaryUSD&&primaryEUR?'Coinbase':!primaryUSD&&!primaryEUR?'Kraken':'Coinbase + Kraken'
 function account(name,value,unit,at,until) {
  const valid=at&&until>now&&amount(value)!==null
  const factor=unit==='USD'?1:unit==='USDT'?usd?.price:null
  const end=unit==='USDT'&&usd?Math.min(until,usd.at+180000):until
  result.accounts.push({name,at,until:end,usd:valid&&factor?amount(value)*factor:null})
 }
 const wallet=data?.pionexAccount
 const sync=data.pionexAccountSync
 const candidates=[]
 const walletOK=wallet?.walletStatus==='OK'&&sync?.status==='OK'
 const observedAt=time(wallet?.walletObservedAt??wallet?.updatedAt??wallet?.snapshotAt)
 if(walletOK)candidates.push({value:wallet.wallet?.totalInUsdt,unit:'USDT',at:observedAt,label:'Wallet'})
 const balances=Array.isArray(p?.manualVenueBalances)?p.manualVenueBalances:[]
 const byName=balances.filter(r=>String(r?.venue??r?.name).trim().toUpperCase()==='PIONEX')
 const record=amount(p?.pionexEquityUsd)!==null?{value:p.pionexEquityUsd,unit:p.pionexEquityCurrency??'USD',at:time(p.pionexEquityUpdatedAt),label:'Depot'}:null
 if(record)candidates.push(record)
 else if(byName.length===1){
  const r=byName[0]
  candidates.push({value:r.valueUsd??r.value,unit:r.currency??(r.valueUsd!=null?'USD':null),at:time(r.updatedAt),label:'Kontoeintrag'})
 }
 const journal=parseOrEmpty(venueHistory)
 if((!walletOK||!observedAt||now-observedAt>=900000||amount(wallet.wallet?.totalInUsdt)===null)&&journal?.source==='POSTGRES_PIONEX_HISTORY'&&journal.version==='PIONEX_HISTORY_V1'&&journal.scope==='PIONEX'&&
    journal.currency==='USD/USDT'&&journal.excludedPoints===0&&Array.isArray(journal.points)&&journal.points.length<=2200){
  const r=journal.points.at(-1)
  if(r?.authorityVersion==='PIONEX_FRESH_V1'&&r.scope==='PIONEX'&&r.source==='PIONEX_WALLET_READ_API'&&
     r.currency==='USD/USDT'&&time(r.sourceAt)===r.sourceAt&&time(r.timestamp)===r.timestamp&&
     Number.isSafeInteger(r.sourceAt)&&Number.isSafeInteger(r.timestamp)&&r.sourceAt<=r.timestamp&&r.timestamp-r.sourceAt<900000&&
     journal.points.every(v=>Number.isSafeInteger(v?.sourceAt)&&v.sourceAt<=r.sourceAt&&(v.sourceAt!==r.sourceAt||v.valueUsd===r.valueUsd)))
   candidates.push({value:r.valueUsd,unit:'USDT',at:r.sourceAt,label:'Wallet-Archiv'})
 }
 const picked=candidates.filter(x=>x.at&&amount(x.value)!==null&&['USD','USDT'].includes(x.unit)).sort((a,b)=>b.at-a.at)[0]
 account('Pionex',picked?.value,picked?.unit,picked?.at??null,(picked?.at??0)+900000)
 result.pionexSource=picked?.label??null
 result.syncAt=time(sync?.lastSuccessAt)
 result.attemptAt=time(sync?.lastAttemptAt)
 // Never forward exchange messages. Ignore errors retained on an older snapshot.
 const expired=x=>typeof x==='string'&&/^(?:pionex_(?:read|bot)_api_)?APIKEY_EXPIRED(?::|$)/.test(x)
 result.healthCode=!sync?'NO_SYNC':sync.status==='DISABLED_MISSING_CREDENTIALS'?'NOT_CONFIGURED':
  sync.status!=='OK'?(expired(sync.error)?'KEY_EXPIRED':'SYNC_FAILED'):
  !walletOK?(expired(wallet?.walletError)?'KEY_EXPIRED':'WALLET_FAILED'):
  !observedAt?'NO_TIME':now-observedAt>=900000?'STALE':
  amount(wallet.wallet?.totalInUsdt)===null?'NO_VALUE':'FRESH'
 result.syncNote=!sync?'Synchronisierung fehlt':sync.status!=='OK'?'Synchronisierung fehlgeschlagen':
  !walletOK?'Wallet nicht verfügbar':!observedAt?'Wallet-Zeit fehlt oder liegt in der Zukunft':
  now-observedAt>=900000?'Wallet älter als 15 Min.':amount(wallet.wallet?.totalInUsdt)===null?'Wallet-Wert fehlt':!usd?'USDT-Kurs fehlt':'Wallet aktuell'
 const manual=validManual(p?.ledgerManualSnapshot,{now})
 const prices=new Map()
 const list=parseOrEmpty(tickers)
 if(readAt&&now-readAt<180000&&Array.isArray(list)&&list.length<=10000){
  for(const item of list)if(item?.symbol){
   prices.set(item.symbol,prices.has(item.symbol)?null:amount(item.price))
  }
 }
 if(manual&&time(manual.observedAt)){
  for(const h of manual.holdings){
   const quantity=Number(h.quantity),price=h.symbol==='USDT'?1:prices.get(h.symbol+'USDT')
   const value=quantity===0?0:price>0&&usd?quantity*price*usd.price:null
   result.holdings.push({symbol:h.symbol,quantity:h.quantity,usd:value})
  }
 }
 const complete=result.holdings.length>0&&result.holdings.every(x=>Number.isFinite(x.usd))
 result.pricedAt=complete?readAt:null
 account('Ledger',complete?result.holdings.reduce((a,h)=>a+h.usd,0):null,'USD',
   time(manual?.observedAt),Math.min(readAt??0,usd?.at??0)+180000)
 const okx=(Array.isArray(p?.manualVenueBalances)?p.manualVenueBalances:[]).filter(r=>
   String(r?.venue??r?.name).trim().toUpperCase()==='OKX'&&
   ['OKX_READ_API_ASSET_VALUATION','USER_CONFIRMED_PORTFOLIO_AUTHORITY'].includes(r?.source))
 const o=okx.length===1?okx[0]:null
 const oa=time(o?.updatedAt??o?.snapshotAt??o?.asOf)
 account('OKX',o?.valueUsd??o?.totalUsd??o?.equityUsd??(o?.currency==='USD'?o.value:null),'USD',oa,(oa??0)+86400000)
 // Only explicit wallet margin. Never infer from valuation, investment or liquidation.
 const w=wallet?.wallet, observed=time(wallet?.walletObservedAt)
 if(wallet?.walletStatus==='OK'&&data.pionexAccountSync?.status==='OK'&&
    w?.botPaginationComplete===true&&w.botScopeCategoriesVerified===true&&
    wallet.walletBotRisk?.supportedScope?.identityComplete===true&&
    Number.isSafeInteger(observed)&&time(observed)===observed&&now-observed<900000&&
    Array.isArray(w.botEntries)&&w.botEntries.length<=500){
  const rows=[],ids=new Set()
  let valid=true
  for(const r of w.botEntries){
   if(typeof r?.buOrderType!=='string'||!r.buOrderType.trim()){valid=false;break}
   if(r.buOrderType.trim().toLowerCase()!=='futures_lite')continue
   const id=r.buOrderId,token=r.investmentToken,category=r.cateType,value=r.dynamicMargin
   if(typeof id!=='string'||!id.trim()||id!==id.trim()||id.length>128||ids.has(id)||
      typeof token!=='string'||!/^[A-Z0-9]{1,16}$/.test(token)||
      typeof category!=='string'||!category.trim()||category.length>80||
      r.liteConflict||r.termsConflict||r.source!=='PIONEX_WALLET_READ_API'||
      !Number.isFinite(value)||value<0){valid=false;break}
   ids.add(id)
   rows.push({id,token,category,value})
  }
  if(valid)result.margin={observed,rows}
 }
 const m=data?.pionexLiquidationMonitor,checked=time(m?.checkedAt)
 result.monitorAt=checked
 result.monitorNote=!m?'Kein Prüfbericht':!checked?'Ungültige Prüfzeit':now-checked>=1800000?'Prüfbericht abgelaufen':
  m.status==='UNAVAILABLE'?'Serverprüfung nicht verfügbar':'Prüfbericht nicht verwertbar'
 result.openWarnings=Array.isArray(m?.unresolvedAlerts)?m.unresolvedAlerts.length:null
 if(checked&&now-checked<1800000&&m.thresholdPct===10&&Array.isArray(m.alerts)&&
    ['OK','ALERT','PARTIAL','ALERT_PARTIAL'].includes(m.status)){
  const alerts=m.alerts.filter(x=>x&&['bot','position'].includes(x.kind)&&
    ['LONG','SHORT','NEUTRAL'].includes(x.side)&&typeof x.symbol==='string'&&x.symbol.length>0&&
    [x.markPrice,x.liquidationPrice,x.distancePct].every(Number.isFinite)&&
    x.markPrice>0&&x.liquidationPrice>0&&x.distancePct<10)
  const count=Number.isSafeInteger(m.checkedCount)&&m.checkedCount>=0?m.checkedCount:null
  const coverage=m.liteCoverage
  const liteComplete=coverage===undefined||(Number.isSafeInteger(coverage?.total)&&
    coverage.total>=0&&coverage.checked===coverage.total)
  const full=liteComplete&&m.coverageComplete===true&&m.unknownCount===0&&count!==null&&count>0&&count>=alerts.length&&
    m.alerts.length===alerts.length&&(m.unresolvedAlerts===undefined||(Array.isArray(m.unresolvedAlerts)&&m.unresolvedAlerts.length===0))&&m.status===(alerts.length?'ALERT':'OK')
  result.monitorNote=full?'Vollständig geprüft':'Abdeckung unvollständig'
  result.risk={checked,count,full,alerts:alerts.map(x=>({symbol:x.symbol.slice(0,40),distance:x.distancePct,side:x.side,kind:x.kind,mark:x.markPrice,boundary:x.liquidationPrice}))}
 }
 // Only attach aggregate evidence to the same partial server check.
 const lite=m?.liteCoverage, sources=wallet?.liteSources
 if(result.risk && ['PARTIAL','ALERT_PARTIAL'].includes(m.status) && m.coverageComplete===false &&
    Number.isSafeInteger(m.unknownCount)&&m.unknownCount>0&&m.unknownCount<=10000){
  result.risk.openCount=m.unknownCount
  if(Number.isSafeInteger(lite?.total)&&lite.total>0&&lite.total<=500&&
     Number.isSafeInteger(lite.checked)&&lite.checked>=0&&lite.checked<lite.total&&
     lite.total-lite.checked<=m.unknownCount){
   const reasons=m.unknownReasons
   const keys=reasons&&typeof reasons==='object'?Object.keys(reasons):[]
   const consistent=keys.every(k=>Number.isSafeInteger(reasons[k])&&reasons[k]>0)&&
     keys.reduce((sum,k)=>sum+reasons[k],0)===m.unknownCount
   const gaps=keys.filter(k=>k.startsWith('LITE_'))
   const reason=consistent&&gaps.length===1&&reasons[gaps[0]]===lite.total-lite.checked&&
     ['LITE_SYMBOL','LITE_ID','LITE_SIDE','LITE_BOUND','LITE_MARK'].includes(gaps[0])?gaps[0]:null
   const attempt=time(m.attemptAt)
   const missing=reason==='LITE_SYMBOL'&&attempt&&attempt<=checked&&checked-attempt<900000&&
     result.healthCode==='FRESH'&&time(wallet.walletObservedAt)===observedAt&&observedAt<=checked&&
     attempt===result.attemptAt&&attempt===result.syncAt&&
     sources?.contracts===0&&sources.list==='NULL_RESULTS'&&sources.accountDetail==='NULL_POSITIONS'
   if(reason && lite.total-lite.checked===m.unknownCount && m.status==='PARTIAL' &&
      m.alerts.length===0 && result.openWarnings===0 && result.healthCode==='FRESH' && result.risk.count>0)
     result.risk.onlyLiteMissing=true
   result.risk.liteGap={total:lite.total,checked:lite.checked,reason,
     listsUntil:missing?Math.min(checked,observedAt,attempt)+900000:null}
  }
 }
 // Secondary position check can raise a warning, never certify complete coverage.
 const posAt=time(wallet?.positionsObservedAt),snapshot=time(wallet?.snapshotAt)
 const positions=wallet?.futuresPositions
 if(sync?.status==='OK'&&wallet?.source==='PIONEX_READ_API'&&wallet.readOnly===true&&
    snapshot&&now-snapshot<300000&&['NO_ACTIVE_TRIGGERS','TRIGGERS_WITHOUT_POSITION',
    'STALE','INCOMPLETE','UNAVAILABLE','NO_MATCH','NO_FRESH_POSITION_TIME'].includes(wallet.stopReadStatus)){
   result.stopProbe={status:wallet.stopReadStatus,at:snapshot}
 }
 if(sync?.status==='OK'&&wallet?.source==='PIONEX_READ_API'&&wallet.readOnly===true&&
    posAt&&snapshot&&posAt<=snapshot&&now-posAt<900000&&Array.isArray(positions)&&positions.length<=500){
  const ids=new Set(),dupes=new Set()
  for(const r of positions){if(ids.has(r?.positionId))dupes.add(r?.positionId);ids.add(r?.positionId)}
  const alerts=[],details=[],stops=[]
  let count=0
  for(const r of positions){
   if(r?.source!=='PIONEX_FUTURES_READ_API'||typeof r.positionId!=='string'||!r.positionId.trim()||dupes.has(r.positionId)||
      typeof r.symbol!=='string'||!r.symbol.trim()||!['LONG','SHORT'].includes(r.side))continue;
   // Position binding is supplied by the server. Liquidation coverage is independent.
   const sl=r.stopEvidence
   let boundStop=false
   if((wallet.stopReadStatus===undefined||wallet.stopReadStatus==='MATCHED')&&
      wallet.futuresPositionsComplete===true&&Number.isFinite(r.markPrice)&&r.markPrice>0&&
      (sl?.basis!=='MARKPRICE'||(r.side==='LONG'?sl.stop<r.markPrice:sl.stop>r.markPrice))&&sl?.source==='PIONEX_POSITION_CLOSE_V1'&&
      sl.symbol===r.symbol&&sl.side===r.side&&['LASTPRICE','MARKPRICE'].includes(sl.basis)&&
      Number.isFinite(sl.stop)&&sl.stop>0&&Number.isFinite(r.avgPrice)&&r.avgPrice>0&&
      Number.isSafeInteger(sl.observed)&&sl.observed<=snapshot&&Math.abs(sl.observed-posAt)<=30000&&
      now-Math.min(sl.observed,posAt)<300000&&r.symbol.length<=40&&
      positions.filter(x=>x?.symbol===r.symbol&&x.side===r.side).length===1){
     boundStop=true
     stops.push({symbol:r.symbol,side:r.side,stop:sl.stop,entry:r.avgPrice,basis:sl.basis,observed:Math.min(sl.observed,posAt)})
   }
   if(![r.markPrice,r.liquidationPrice].every(n=>Number.isFinite(n)&&n>0))continue
   const distance=Number(((r.side==='LONG'?1:-1)*(r.markPrice-r.liquidationPrice)/r.markPrice*100).toPrecision(14))
   if(!Number.isFinite(distance))continue
   count++
   const detail={symbol:r.symbol.slice(0,40),side:r.side,kind:'position',mark:r.markPrice,boundary:r.liquidationPrice,distance}
   if(Number.isFinite(r.avgPrice)&&r.avgPrice>0)detail.entry=r.avgPrice
   detail.boundStop=boundStop
   details.push(detail)
   if(distance<10)alerts.push(detail)
  }
  result.verifiedStops=stops
  result.futures={observed:posAt,reported:positions.length,rows:details.sort((a,b)=>a.distance-b.distance)}
  if(count&&!result.risk){
   result.risk={checked:posAt,count,full:false,alerts,local:true}
   result.monitorNote+=' · Nur Futures-Positionen lokal geprüft, Bots offen'
  }
 }
 const merged=new Map()
 for(const source of [month,history]){
  const trading=[]
  const rows=validatedHistory(parseOrEmpty(source),now,trading)
  if(rows.length!==trading.length)continue
  rows.forEach((row,i)=>merged.set(row.at,[row,trading[i]]))
 }
 const pairs=[...merged.values()].sort((a,b)=>a[0].at-b[0].at)
 result.history=pairs.map(pair=>pair[0])
 result.pionexHistory=pairs.map(pair=>pair[1])
 return JSON.stringify(result)
}

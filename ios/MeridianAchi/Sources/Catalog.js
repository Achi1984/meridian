const root='https://raw.githubusercontent.com/Achi1984/meridian/'
const paper='btc-entry-quartile-forward btc-direction-forward btc-funding-carry whale-copy-forward wld-breakout-forward meridian-forward meridian-forward-listing okx-demo-d2 btc-regime-hybrid btc-hybrid-short-exception wallet-paper btc-fear-forward btc-grid-paper btc-macd-ema200-forward xrp-confirmation-forward v4-funding-spread-stage-b short-radar fib-demo top100-runner-early emerging-spot-paper okx-rejection-paper okx-demo-pilot okx-swing-demo okx-filter-demo'.split(' ')
const sources={
 barometer:root+'v12-market126/barometer.json',
 'v12-winners140':root+'v12-winners140/report.json',
 'v12-volume176':root+'v12-volume176/Dashboard.md',
 server:'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/paper/overview',
 ...Object.fromEntries(paper.map(x=>[x,root+'paper-dashboard-data/'+x+'.json']))
}
function epoch(x){
 const t=typeof x==='string'?Date.parse(x):typeof x==='number'&&x<1e11?x*1000:x
 if(!Number.isSafeInteger(t)||t<Date.UTC(2020,0)||t>=Date.UTC(2027,0)||t>Date.now())throw Error('Zeitgrenze')
 return t
}
const n=v=>Number.isFinite(v)?v:null
const delta=(a,b)=>n(a)!==null&&n(b)!==null?a-b:null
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
 }
 }else if(key==='v12-winners140'){
 at=epoch(d.as_of_ms)
 for(const r of [...d.accounts,...d.legacy]){
 if(['legacy-Short-compound','legacy-Long-compound'].includes(r.branch))continue
 if(typeof r.branch!=='string')throw Error('Konto')
 const name=r.name||r.branch.replace(/^v12-|^mr-paper-/,'').replaceAll('-',' ').toUpperCase()
 const ok=r.observed_ms!=null
 add(name,ok?r.total_net_usdt:null,ok?r.equity_usdt:null,'USDT',[r.version,ok?r.health:'Stand fehlt',...(r.warnings||[])].filter(Boolean).join(' · '),r.observed_ms??at,r.role==='legacy'?'Vergleich':r.role==='forward'?'Forward':'V12',r.open,r.closed)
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
   if(!Array.isArray(r.ledger))return
   const started=epoch(d.start_ms),initial=n(d.rules?.initial_usdt)
   if(!(initial>0)||started>at||r.ledger.length!==r.trades||!Number.isFinite(r.net))throw Error('WLD Journal')
   const trades=r.ledger.map(t=>{
    const exit=epoch(t.exit_bar_ms)
    if(exit<started||exit>at||!Number.isFinite(t.net))throw Error('WLD Zeit')
    return {at:exit,net:t.net,fee:n(t.fees),funding:delta(0,t.funding_paid),slip:n(t.slippage)}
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
 add('Top 100 Early',null,v?Number(v):null,'USDT','Liquidationswert');break}
 case 'emerging-spot-paper':each(d.arms,(k,r)=>add('Spot '+k,delta(r.netEquity,d.initialCashPerArm),r.netEquity,'USDC','',at,'Paper',r.open,r.closed));break
 case 'okx-rejection-paper':for(const k of ['historyFilter','control'])add('OKX '+k,null,d[k].equity,'USDT','Archiv',at,'Archiv',d[k].open,d[k].closed);break
 case 'okx-demo-pilot':case 'okx-swing-demo':case 'okx-filter-demo':add(key,null,null,'',d.action??d.observation?.flatStartSignal??'Demo',at,'Demo',null,d.closed);break
 }
 }
 if(!rows.length||new Set(rows.map(r=>r.id)).size!==rows.length)throw Error('Schema')
 return {at,rows}
}

// Bundled data adapters only. Remote content is always passed as data.
function decodeReport(key, raw) {
 const d=key==='v12-volume176'?raw:JSON.parse(raw)
 let output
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
    return {at:t.exitBar,net:t.net.compound,fee:n(t.fees?.compound),funding:n(t.funding?.compound),uncertain:!Array.isArray(t.unverifiedFundingHours)||t.unverifiedFundingHours.length>0}
   })
   if(Math.abs(trades.reduce((a,t)=>a+t.net,1000)-c.balance)>.02)throw Error('Saldo')
   const gaps=b.trades.filter(x=>x.unverifiedFundingHours?.length).length
   return {id:side,initial:1000,started:d.start,name:'BTC '+side,net:c.balance-1000,equity:c.equity,unit:'USDT',at,group:side==='Long'?'Archiv':'Paper',note:[b.decision?.reason,gaps?('Funding teilweise ungeprüft · '+gaps+' Trades'):''].filter(Boolean).join(' · '),closed:c.closed,open:b.position===null?0:b.position?1:null,peak:c.peak,through,trades}
  })
  output={at,rows}
 }else if(key==='cubrik'){
  if(d.account!=='demo')throw Error('Demo')
  const at=epoch(d.asOf)
  output={at,rows:d.agents.map(a=>({id:'cubrik:'+a.key,group:'Demo',name:a.name,net:n(a.realizedUsd),unit:'USD',at,note:'Realisiert · '+(a.status||'') })) }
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
  if(at>epoch(d.as_of))throw Error('Zeit')
  output={at,rows:d.research.rows.filter(r=>['forward','holdout','stress'].includes(r.phase)).map(r=>({id:r.phase+':'+r.variant,name:r.variant,net:n(r.net),unit:'USDT',at,group:r.phase,note:'Ohne besten Trade: '+(n(r.ex_best)?.toFixed(2)??'–')+' USDT',closed:n(r.trades)}))}
 }else if(key==='watch'){
  const at=epoch(d.asOf)
  if(!Array.isArray(d.alarms)||!Array.isArray(d.notes))throw Error('Alarm')
  output={at,rows:[],messages:[...d.alarms,...d.notes].map(x=>typeof x==='string'?x:JSON.stringify(x)),alarmCount:d.alarms.length}
 }else output=parse(key,d)
 if(output.rows.some(r=>!r.id||!r.name||epoch(r.at)>output.at)||new Set(output.rows.map(r=>r.id)).size!==output.rows.length)throw Error('Zeilen')
 return JSON.stringify(output)
}
function endpoints(){
 const p= root+'paper-dashboard-data/'
 return JSON.stringify({...sources,compound:p+'btc-compound-paper.json',cubrik:p+'cubrik-demo-ledger.json',mt:p+'meridian-forward-mt.json',watch:p+'watchdog-status.json',research:root+'v12-data/output/report.json'})
}

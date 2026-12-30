const root='https://raw.githubusercontent.com/Achi1984/meridian/'
export const ME1='meridian-forward-month-end'
export const STABLE='top100-runner-stable-ab'
// These paper runs were disabled manually. Keep their final reports immutable.
const frozen='bb7e6796032b8518ccc7fa0f5462fa855d70a76e'
const stopped=['btc-grid-paper','btc-scalp-paper','fib-swing-paper','btc-macd-ema200-forward',
 'xrp-confirmation-forward','okx-rejection-paper','okx-swing-demo']
const paper='btc-entry-quartile-forward btc-direction-forward btc-funding-carry whale-copy-forward wld-breakout-forward meridian-forward meridian-forward-listing okx-demo-d2 btc-regime-hybrid btc-hybrid-short-exception wallet-paper btc-fear-forward v4-funding-spread-stage-b short-radar fib-demo top100-runner-early emerging-spot-paper okx-demo-pilot okx-filter-demo'.split(' ')
export const sources={
 'v12-winners140':root+'v12-winners140/report.json',
 'v12-volume176':root+'v12-volume176/Dashboard.md',
 server:'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/paper/overview',
 ...Object.fromEntries([...paper,ME1].map(x=>[x,root+'paper-dashboard-data/'+x+'.json'])),
 ...Object.fromEntries(stopped.map(x=>[x,root+frozen+'/'+x+'.json']))
}
// Operational reporting only: no research permission or authentication grant.
export function isReportingTimestamp(t,now=Date.now()){
 return Number.isSafeInteger(t)&&Number.isSafeInteger(now)&&t>=Date.UTC(2020,0)&&t<=now+60000
}
// A valid report date does not establish independence from development.
export function isLegacyResearchTimestamp(t,now=Date.now()){
 return isReportingTimestamp(t,now)
}
export function epoch(x){
 const t=typeof x==='string'?Date.parse(x):typeof x==='number'&&x<1e11?x*1000:x
 if(!isReportingTimestamp(t))throw Error('Zeitgrenze')
 return t
}
const n=v=>Number.isFinite(v)?v:null
const delta=(a,b)=>n(a)!==null&&n(b)!==null?a-b:null

function sessionDate(s,upper){
 if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s)||new Date(s).toISOString().slice(0,10)!==s||
    Date.parse(s)>upper)throw Error('ME1 Sitzung')
 return s
}
function monthEnd(d){
 const at=epoch(d.asOf),last=sessionDate(d.lastSession,at),{days,stats,from}=d.scored
 if(d.id!=='MERIDIAN-ME1-MONTH-END-FLOW'||d.mode!=='paper'||d.orders!==0||
    from!=='2027-02-01'||d.technicalRun?.scored!==false||!Number.isSafeInteger(days)||days<0||
    (days>0)!==(last>from)||!Array.isArray(d.missed)||!Array.isArray(d.revisions))throw Error('ME1 Bericht')
 if(d.abortedAt!==null&&sessionDate(d.abortedAt,Date.parse(last))<=from)throw Error('ME1 Abbruch')
 const phase=d.abortedAt?'Gestoppt · '+d.abortedAt:days?days+' Wertungstage':
   last<'2027-01-04'?'Start 04.01.2027':'Techniklauf · ohne Wertung'
 const rows=['A','B'].map(book=>{
  const {returnPct,maxDrawdownPct}=stats[book]
  if(!Number.isFinite(returnPct)||!Number.isFinite(maxDrawdownPct)||maxDrawdownPct>0||
     (!days&&(returnPct!==0||maxDrawdownPct!==0)))throw Error('ME1 Kennzahlen')
  return {id:ME1+':'+book,key:ME1,name:'ME1 · Monatsende '+book,at,phase,session:last,
   group:d.abortedAt?'Archiv':'Forward',unit:'%',net:days?returnPct:null,dd:days?maxDrawdownPct:null,
   missed:d.missed.length,revisions:d.revisions.length,
   note:book==='A'?'Umschichtung zum Schlusskurs':'Umschichtung zur nächsten Eröffnung'}
 })
 return {at,rows}
}

// Only a confirmed stop and matching public snapshot bytes supersede the legacy comparison.
export async function stoppedStable(read){
 const receipt=await read(root+'paper-archive/archive/paper-bots/'+STABLE+'/stopped.json','optional')
 if(receipt===null)return null
 if(receipt.bot!==STABLE||receipt.status!=='stopped'||!/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/.test(receipt.stopped_at)||
    !['manifest_sha256','report_sha256','state_sha256'].every(k=>/^[0-9a-f]{64}$/.test(receipt[k])))
  throw Error('Stoppnachweis')
 const stop=epoch(receipt.stopped_at)
 const [bytes]=await Promise.all(['report','state'].map(async part=>{
  const data=await read(root+'paper-dashboard-data/'+STABLE+(part==='state'?'-state':'')+'.json','bytes')
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',data))
  const hex=Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('')
  if(hex!==receipt[part+'_sha256'])throw Error('Prüfsumme')
  return data
 }))
 const d=JSON.parse(new TextDecoder().decode(bytes)),at=epoch(d.asOf)
 if(at>stop||d.paperOnly!==true)throw Error('Endstand')
 const rows=['baseline','excludeUsdStablecoins'].map((arm,i)=>{
  const r=d.arms[arm],balance=r.liquidationEquityUSDT
  const equity=r.complete===true&&typeof balance==='string'&&balance.trim()!==''?n(Number(balance)):null
  return {key:STABLE,id:STABLE+':'+arm,name:i?'Top 100 B · ohne USD-Stablecoins':'Top 100 A · alle',
   equity,unit:'USDT',at,group:'Archiv',closed:n(r.closed),open:n(r.open),
   note:equity===null?'Endbewertung unvollständig':'Liquidationswert inkl. offener Positionen'}
 })
 return {at,rows}
}
export function reportRows(reports){
 return [...reports.values()].flatMap(r=>r.rows).filter(row=>!row.stableArm||!reports.has(STABLE))
}
export function visibleAccounts(rows,archive=false,stars=null){
 const matching=rows.filter(a=>(a.group==='Archiv')===archive)
 if(!stars)return matching
 const pinned=matching.filter(a=>stars.includes(a.id))
 return pinned.length?pinned:matching.filter(a=>a.id==='Short')
}
export function parse(key,d){
 if(key===ME1)return monthEnd(d)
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
 if(r.branch==='legacy-Long-fixed')rows.at(-1).group='Archiv'
 if(['legacy-baseline','legacy-excludeUsdStablecoins'].includes(r.branch)&&r.path===STABLE+'-state.json')rows.at(-1).stableArm=true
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
 case 'btc-funding-carry':{
 const ended=['final','archived'].includes(d.phase)
 each(d.accounts,(k,r)=>add('BTC Carry '+k,r.pnl,r.equity,'USDT',
  ended?'Testende · inkl. Ausstiegsreserve':'Mit Ausstiegsreserve',at,ended?'Archiv':'Paper',
  n(r.quantity)===null?null:Number(r.quantity!==0),r.exits))
 break}
 case 'whale-copy-forward':each(d.summary,(k,r)=>{if(r?.equity!=null)forward('Whale '+k,delta(r.equity,d.books.initialCash),r.equity,'',r.open,r.closed)});break
 case 'wld-breakout-forward':each(d.accounts,(k,r)=>forward('WLD '+k,r.total_net,r.equity,'Kerzenmodell',null,r.trades));break
 case 'meridian-forward':each(d.variants,(k,r)=>add(k+' '+r.label,null,null,'%', 'Einzelmärkte · keine Kontosumme',at,'Forward',null,r.closedTrades));break
 case 'meridian-forward-listing':{
 const r=d.summary
 add('Listing Short',n(r.realizedPctAccount)!=null&&n(r.openPctAccount)!=null?r.realizedPctAccount+r.openPctAccount:null,null,'%','Mit offener Bewertung',at,'Forward',r.open,r.closed);break}
 case 'okx-demo-d2':add('OKX D2',null,d.equityUsd?Number(d.equityUsd):null,'USD','Kontowert',at,'Demo',d.positions.length);break
 case 'btc-regime-hybrid':each(d.forward.accounts,(k,r)=>forward('BTC Regime '+k,delta(r.equity,1000),r.equity,'Fundingmodell',null,r.closed));break
 case 'btc-hybrid-short-exception':each(d.results,(k,r)=>forward('BTC Ausnahme '+k,r.totalNet,null,r.fundingVerified?'':'Funding vorläufig',null,r.closed));break
 case 'wallet-paper':for(const k of ['copy','confirmation'])add('Wallet '+k,null,d[k]?.valuation?.equityBeforeExitFees,'USDT','Vor Ausstiegsgebühren');break
 case 'btc-fear-forward':add('BTC Fear',null,null,'','Beobachtung',at,'Signal');break
 case 'btc-grid-paper':each(d.accounts,(k,r)=>{
  const qty=n(d.accountStates?.[k]?.btc)
  add('BTC Spot Grid · '+k,null,r.equity,'USDT',qty>0?'Bei Stopp offen · Restbestand bewertet':'Letzter Kontowert',
   at,'Archiv',qty===null?null:Number(qty>0),r.cycles)
 });break
 case 'btc-macd-ema200-forward':case 'xrp-confirmation-forward':{
 const name={'btc-macd-ema200-forward':'BTC MACD / EMA200','xrp-confirmation-forward':'XRP Confirmation'}[key]
 each(d.accounts,(k,r)=>add(name+' · '+k,null,r.equity,'USDT',d.observed_ms||d.asOf?'Letzter Kontowert':'Zeit der nächsten Kerze',at,'Archiv',r.position?1:null,r.trades));break}
 case 'btc-scalp-paper':add('BTC 1m Scalp',null,d.balance,'USDT','Realisiert vor Funding',at,'Archiv',d.position===null?0:d.position?1:null,d.closed);break
 case 'fib-swing-paper':each(d.arms,(k,r)=>add('BTC Fib Swing · '+k,null,r.balances.compound,'USDT','Compound vor Funding',at,'Archiv',null,r.closed));break
 case 'v4-funding-spread-stage-b':add('Funding Spread V4',null,null,'',d.status,at,'Signal');break
 case 'short-radar':add('BTC Volumen · Radar',null,null,'','Marktbeobachtung',at,'Signal');break
 case 'fib-demo':for(const frame of Object.keys(d.frames)){
 const trades=d.paper.filter(t=>t.frame===frame)
 add('FIB '+frame,null,null,'','Paper-Beobachtung',at,'Paper',trades.filter(t=>t.state==='open').length,trades.filter(t=>t.state==='closed').length)}break
 case 'top100-runner-early':{const v=d.portfolio?.liquidationEquityUSDT
 add('Top 100 Early',null,v?Number(v):null,'USDT','Liquidationswert');break}
 case 'emerging-spot-paper':each(d.arms,(k,r)=>add('Spot '+k,delta(r.netEquity,d.initialCashPerArm),r.netEquity,'USDC','',at,'Paper',r.open,r.closed));break
 case 'okx-rejection-paper':for(const k of ['historyFilter','control'])add('OKX Rejection · '+k,null,d[k].equity,'USDT','Letzter Kontowert',at,'Archiv',d[k].open,d[k].closed);break
 case 'okx-swing-demo':add('OKX Swing · Demo',null,null,'','Beendet · kein Kontowert im Bericht',at,'Archiv');break
 case 'okx-demo-pilot':case 'okx-filter-demo':add(key,null,null,'',d.action??d.observation?.flatStartSignal??'Demo',at,'Demo',null,d.closed);break
 }
 }
 if(!rows.length||new Set(rows.map(r=>r.id)).size!==rows.length)throw Error('Schema')
 return {at,rows}
}

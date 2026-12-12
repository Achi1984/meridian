import {strategyLamp} from './paper-group-pnl.js?v=B20-M11-FIX11';
import {okxStatus} from './paper-status.js?v=B20-M11-FIX11';
const source = 'https://api.github.com/repos/Achi1984/meridian/contents/okx-demo-pilot.json?ref=paper-dashboard-data';
const amount = number => number.toLocaleString('de-AT', {maximumFractionDigits: 8});

const swingSource = source.replace('okx-demo-pilot.json', 'okx-swing-demo.json');
const actions = new Map([
  ['pilot superseded', 'Einstiege an Long/Short-Demopilot übergeben'], ['wait', 'Wartet auf Einstieg'], ['hold', 'Position offen'],
  ['entry unfilled', 'Einstieg ohne Ausführung'], ['entry window ended', 'Einstiegsfenster beendet'],
  ['closed', 'Trade abgeschlossen']
]);

export function matchFibDemo(paperTrade, demoTrades) {
  const matches = demoTrades.filter(trade => trade.frame === paperTrade.frame &&
    trade.bar === paperTrade.bar && trade.side === paperTrade.side);
  return matches.length === 1 ? matches[0] : null;
}

function fibTradeIdentity(trade, frame) {
  if (trade?.frame !== frame || !Number.isSafeInteger(trade.bar) ||
      !['buy','sell'].includes(trade.side)) return null;
  return frame+'|'+trade.bar+'|'+trade.side;
}

function positivePrice(value) {
  if ((typeof value !== 'string' && typeof value !== 'number') ||
      (typeof value === 'string' && !value.trim())) return null;
  const price=Number(value);
  return Number.isFinite(price)&&price>0?price:null;
}

export function latestMatchedFibExit(paperTrades, demoTrades, frame) {
  const papers=Array.isArray(paperTrades)?paperTrades:[];
  const demos=Array.isArray(demoTrades)?demoTrades:[];
  const counts=trades=>{
    const result=new Map();
    for(const trade of trades){
      const key=fibTradeIdentity(trade,frame);
      if(key)result.set(key,(result.get(key)||0)+1);
    }
    return result;
  };
  const paperCounts=counts(papers),demoCounts=counts(demos),pairs=[];
  for(const paper of papers){
    const key=fibTradeIdentity(paper,frame);
    if(paper?.state!=='closed'||!key||paperCounts.get(key)!==1||demoCounts.get(key)!==1)continue;
    const demo=demos.find(trade=>fibTradeIdentity(trade,frame)===key);
    if(demo?.state!=='closed')continue;
    const paperExit=positivePrice(paper.exit);
    const demoFill=demo.okxExitFill?.avgPx==null
      ?positivePrice(demo.exit):positivePrice(demo.okxExitFill.avgPx);
    if(paperExit===null||demoFill===null)continue;
    const direction=paper.side==='buy'?1:-1;
    pairs.push({paper,demo,paperExit,demoFill,
      differenceBps:direction*(demoFill-paperExit)/paperExit*10000});
  }
  if(!pairs.length)return null;
  const latestBar=Math.max(...pairs.map(pair=>pair.paper.bar));
  const latest=pairs.filter(pair=>pair.paper.bar===latestBar);
  return latest.length===1?latest[0]:null;
}

export function fibExitEvidence(paperTrade, demoTrades, interval) {
  const order=matchFibDemo(paperTrade,demoTrades);
  const reasons={stop:'Stopp ausgelöst',target:'Ziel erreicht',four_bar_loss:'Verlustausstieg nach vier Kerzen'};
  const configuredLevels=[];
  const triggerDetails=[];
  const trigger=order?.okxExitTrigger;
  const config=order?.okxExitConfig??trigger;
  const value = raw => typeof raw === 'string' ? raw.trim() :
    Number.isFinite(raw) ? String(raw) : '';
  for (const [label, price, type] of [
    ['Take-Profit', config?.tpTriggerPx, config?.tpTriggerPxType],
    ['Stop-Loss', config?.slTriggerPx, config?.slTriggerPxType]
  ]) {
    if (value(price)) configuredLevels.push(label+' '+value(price)+(value(type)?' ('+value(type)+')':''));
  }
  if (trigger?.state === 'effective') {
    const reportedSide = value(trigger.actualSide);
    const sideLabel = {tp:'Take-Profit',sl:'Stop-Loss'}[reportedSide];
    triggerDetails.push(sideLabel || 'Ausgelöst · Ausstiegsgrund unbekannt');
    if (value(trigger.actualPx)) triggerDetails.push('OKX-Orderpreis (actualPx) '+value(trigger.actualPx));
    if (Number(trigger.triggerTime)>0) triggerDetails.push('Auslösezeit '+value(trigger.triggerTime));
  }
  const fill=order?.okxExitFill;
  const fillPrice=value(fill?.avgPx)||value(order?.exit)||null;
  const fillTime=fill?.fillTime??order?.exitFillAt;
  return {
    order,
    paperCandleAt:Number.isSafeInteger(paperTrade.exitCandleAt)&&paperTrade.exitCandleAt>0
      ?paperTrade.exitCandleAt+interval:null,
    paperReason:reasons[paperTrade.exitReason]||null,
    configuredLevels,
    triggerDetails,
    fillPrice,
    fillTime:Number.isSafeInteger(fillTime)&&fillTime>0?fillTime:null
  };
}

export function swingText(report) {
  const {action, asOf, flatStartSignal, positionBTC} = report;
  if (!actions.has(action) || !Number.isFinite(Date.parse(asOf))) throw Error('invalid swing report');
  const parts = ['BTC-Swingbot · ' + actions.get(action),
    'Stand ' + new Date(asOf).toLocaleString('de-AT', {timeZone:'Europe/Vienna'}) + ' (Wien)'];
  if (flatStartSignal) {
    if (!['FLAT', 'LONG', 'SHORT'].includes(flatStartSignal)) throw Error('invalid signal');
    parts.push('Einstiegssignal ' + flatStartSignal);
  }
  if (action === 'hold') {
    if (!['0.0001', '-0.0001'].includes(positionBTC)) throw Error('invalid position');
    parts.push('Position ' + amount(Number(positionBTC)) + ' BTC');
  } else {
    parts.push('Position 0 BTC');
  }
  if (action === 'closed') {
    const pnl = report.realizedAfterTradingFeesUSDC;
    if (typeof pnl !== 'string' || !pnl.trim() || !Number.isFinite(Number(pnl))) throw Error('invalid PnL');
    parts.push('Realisiert nach Handelsgebühren ' + amount(Number(pnl)) + ' USDC (vor Funding)');
  } else {
    parts.push('0 abgeschlossene Strategietrades');
  }
  return parts.join(' · ');
}

export function mountOkxDemo(section) {
  const doc = section.ownerDocument;
  const status = doc.createElement('p');
  status.setAttribute('role', 'status');
  const button = doc.createElement('button');
  button.type = 'button';
  button.textContent = 'Demokonto aktualisieren';
  const bots = doc.createElement('p');
  bots.setAttribute('role', 'status');
  const lamp = strategyLamp(section);
  const concise = doc.createElement('div');
  concise.className='okx-direction-overview';
  const details = doc.createElement('details');
  const title = doc.createElement('summary');
  title.textContent = 'Handelsverlauf & Berichte';
  details.append(title, bots, status);
  section.append(concise, details, button);
  async function loadBots() {
    try {
      const response = await fetch(source.replace('okx-demo-pilot.json', 'okx-filter-demo.json'),
        {credentials:'omit', cache:'no-store', headers:{Accept:'application/vnd.github.raw+json'},
         signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw Error('unavailable');
      const report = await response.json();
      bots.textContent = filterText(report);
      const [tone,label,detail] = okxStatus(report);
      lamp(tone,label);
      const fills = Object.values(report.sessions).filter(r=>r.state==='closed' && r.demoFilled);
      const direction=report.observation.flatStartSignal;
      const chip=doc.createElement('strong');
      const colors={LONG:['#14372d','#86edbc'],SHORT:['#412630','#ffadad'],FLAT:['#243144','#c2cedd']};
      const [background,color]=colors[direction];
      chip.style.cssText='display:inline-block;border-radius:5px;padding:2px 8px;background:'+background+';color:'+color;
      chip.textContent={LONG:'Long',SHORT:'Short',FLAT:'Kein Signal'}[direction];
      const heading=doc.createElement('p');
      heading.append('Letztes Signal · ',chip);
      const performance=doc.createElement('p');
      if(fills.length){
        const settled=fills.every(trade=>typeof trade.demoNetUSDC==='string'&&trade.demoNetUSDC.trim()!=='');
        const field=settled?'demoNetUSDC':'demoAfterFees';
        if(fills.some(trade=>typeof trade[field]!=='string'||!trade[field].trim()||!Number.isFinite(Number(trade[field]))))
          throw Error('invalid demo result');
        const pnl=fills.reduce((sum,trade)=>sum+Number(trade[field]),0);
        const value=doc.createElement('strong');
        value.textContent=(pnl>0?'+':'')+amount(pnl)+' USDC';
        value.className=pnl>0?'paper-gain':pnl<0?'paper-loss':'';
        performance.append(settled?'Demo netto · ':'Demo vor Funding · ',value,' · '+fills.length+(fills.length===1?' Abschluss':' Abschlüsse'));
      }else{
        performance.textContent='Noch kein abgeschlossener Demotrade';
      }
      concise.replaceChildren(heading,performance);
      if(detail!=='Wartet auf Signal'&&detail!=='Signal '+direction){
        const state=doc.createElement('small');
        state.textContent=detail;
        if(tone==='warn')state.style.color='#ffd18b';
        concise.append(state);
      }
    } catch {
      lamp('unknown','Unbekannt');
      concise.textContent = 'Demobericht nicht verfügbar.';
      bots.textContent = 'BTC Long/Short · Demobericht derzeit nicht verfügbar.';
    }
  }
  async function loadPilot() {
    try {
      const response = await fetch(source, {credentials:'omit', cache:'no-store',
        headers:{Accept:'application/vnd.github.raw+json'}, signal:AbortSignal.timeout(10000)});
      if (response.status === 404) {
        status.textContent = 'Wartet auf den ersten abgeschlossenen OKX-Paperlauf.';
        return;
      }
      if (!response.ok) throw Error('report unavailable');
      const r = await response.json();
      if (![r.net,r.fees,r.available].every(Number.isFinite) || r.closed !== 2 ||
          r.position !== 0 || !Number.isFinite(Date.parse(r.asOf)) ||
          r.instrument !== 'BTC-USD_UM_XPERP-310328') throw Error('invalid report');
      const time = new Date(r.asOf).toLocaleString('de-AT', {timeZone:'Europe/Vienna'});
      status.textContent = 'Technischer Pilot · Stand ' + time + ' (Wien) · Verfügbar ' + amount(r.available) +
        ' USDC · 2 geschlossene BTC-Demotrades · Position 0 BTC · Netto-PnL ' +
        amount(r.net) + ' USDC · Gebühren ' + amount(r.fees) + ' USDC';
    } catch {
      status.textContent = 'OKX-Demobericht derzeit nicht verfügbar.';
    }
  }
  async function refresh() {
    if (button.disabled) return;
    button.disabled = true;
    try {
      await Promise.all([loadBots(), ...(details.open ? [loadPilot()] : [])]);
    } finally {
      button.disabled = false;
    }
  }
  details.addEventListener('toggle', () => { if (details.open) void loadPilot(); });
  button.addEventListener('click', refresh);
  status.textContent = 'Bericht beim Öffnen laden.';
  section.addEventListener('toggle', () => {
    if (section.open) refresh();
  });
  return refresh;
}

export function createSwingArchive() {
  const section=document.createElement('details');
  section.id='okx-swing-archive';
  section.className='card';
  const heading=document.createElement('summary');
  heading.textContent='BTC-Swingpilot · OKX-Demo';
  const status=document.createElement('p');
  status.setAttribute('role','status');
  section.append(heading,status);
  let busy=false;
  section.addEventListener('toggle',async()=>{
    if(!section.open||busy)return;
    busy=true;
    status.textContent='Bericht wird geladen …';
    try{
      const response=await fetch(swingSource,{credentials:'omit',cache:'no-store',
        headers:{Accept:'application/vnd.github.raw+json'},signal:AbortSignal.timeout(10000)});
      if(!response.ok)throw Error('report');
      status.textContent=swingText(await response.json());
    }catch{status.textContent='BTC-Swingbot · Strategiebericht derzeit nicht verfügbar.';}
    finally{busy=false;}
  });
  return section;
}

export function filterText(report) {
  const obs = report.observation;
  if (report.instrument !== 'BTC-USD_UM_XPERP-310328' ||
      !['FLAT', 'LONG', 'SHORT'].includes(obs?.flatStartSignal) ||
      !Number.isFinite(Date.parse(report.asOf))) throw Error('invalid report');
  const rows = Object.values(report.sessions);
  const states = {reserved:'Orderbestätigung ausstehend', tracking:'Ausstieg wird überwacht',
    exit_due:'Abschluss wird abgeglichen', closed:'Abgeschlossen'};
  const parts = ['BTC Long/Short · OKX-Demo',
    'Stand ' + new Date(report.asOf).toLocaleString('de-AT',{timeZone:'Europe/Vienna'}) + ' (Wien)',
    'Signal ' + obs.flatStartSignal];
  if (obs.status !== 'EVALUATED') parts.push('Filter wartet auf Stundenvergleich');
  else if (obs.flatStartSignal !== 'FLAT') {
    parts.push((obs.filteredLong || obs.filteredShort) ? 'Einstieg zugelassen' : 'Einstieg gefiltert');
  }
  const sum = (items, field) => amount(items.reduce((total, r) => {
    if (typeof r[field] !== 'string' || !Number.isFinite(Number(r[field]))) throw Error('invalid PnL');
    return total + Number(r[field]);
  }, 0));
  for (const side of ['LONG','SHORT']) {
    const trades = rows.filter(r => r.signal === side);
    const completed = trades.filter(r => r.state === 'closed');
    const fills = completed.filter(r => r.demoFilled);
    parts.push(side + ' · ' + fills.length + ' abgeschlossene Demotrades' +
      (fills.length ? ' · ' + sum(fills,'demoAfterFees') + ' USDC nach Handelsgebühren, vor Funding' : ''));
    if (fills.length) {
      const settled = fills.filter(r => typeof r.demoNetUSDC === 'string');
      if (settled.length === fills.length) {
        parts.push('Netto inkl. Funding ' + sum(settled,'demoNetUSDC') +
          ' USDC · davon Funding ' + sum(settled,'fundingUSDC') + ' USDC');
      } else {
        parts.push('Funding-Abgleich offen für ' + (fills.length - settled.length) + ' Demotrade(s)');
      }
    }
    if (completed.length) parts.push('Papiervergleich vor Funding · Basis ' + sum(completed,'modelBase') +
      ' / Filter ' + sum(completed,'modelFiltered') + ' USDC');
    const last = trades.at(-1);
    if (last) parts.push('Letztes Signal ' + last.day + ' · ' + states[last.state] +
      (last.demoFilled ? ' · Einstieg ausgeführt' : last.accepted ? ' · kein bestätigter Fill' : ' · ausgelassen'));
  }
  return parts.join(' · ');
}

export function createShortComparison(study) {
  const lamp=strategyLamp(study);
  const status=document.createElement('p');
  status.setAttribute('role','status');
  const accounts=document.createElement('div');
  const retry=document.createElement('button');
  retry.type='button';
  retry.textContent='Vergleich aktualisieren';
  const money=new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});
  async function refresh() {
    if(retry.disabled) return;
    retry.disabled=true;
    try {
      const response=await fetch('https://api.github.com/repos/Achi1984/meridian/contents/okx-rejection-paper.json?ref=paper-dashboard-data',{
        cache:'no-store',credentials:'omit',headers:{Accept:'application/vnd.github.raw+json'},signal:AbortSignal.timeout(10000)});
      if(!response.ok) throw Error('unavailable');
      const report=await response.json();
      const time=Date.parse(report.asOf);
      const phases={planned:'Geplant',running:'Paperlauf',final:'Abgeschlossen'};
      if(!Number.isFinite(time)||!Object.hasOwn(phases,report.phase)) throw Error('report');
      const rows=[];
      for(const [name,a] of [['Mit Historienfilter',report.historyFilter],['Ohne Historienfilter',report.control]]) {
        if(!Number.isFinite(a?.equity)||![a.open,a.closed].every(n=>Number.isSafeInteger(n)&&n>=0)) throw Error('account');
        const row=document.createElement('p');
        const value=document.createElement('strong');
        value.textContent=money.format(a.equity)+' USDT';
        value.className=a.equity>1000?'paper-gain':a.equity<1000?'paper-loss':'';
        row.append(name+' · ',value,document.createElement('br'),a.closed+' geschlossen · '+a.open+' offen');
        rows.push(row);
      }
      accounts.replaceChildren(...rows);
      const stale=report.phase!=='final' && Date.now()-time>6*3600000;
      const planned=report.phase==='planned';
      if (planned && Date.now()<Date.UTC(2026,10,28,16)) lamp('warn','Start 17:00 Uhr');
      else if(stale || planned) lamp('warn',planned?'Erster Lauf ausstehend':'Stand veraltet');
      else if(report.phase==='final') lamp('off','Beendet');
      else lamp('on','Aktiv');
      status.textContent=phases[report.phase]+' · '+new Date(time).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien'+(stale?' · Stand veraltet':'');
    } catch {
      accounts.replaceChildren();
      lamp('unknown','Daten fehlen');
      status.textContent='Vergleich derzeit nicht abrufbar.';
    } finally { retry.disabled=false; }
  }
  retry.addEventListener('click',refresh);
  study.addEventListener('toggle',()=>{if(study.open) refresh();});
  study.append(status,accounts,retry);
  return refresh;
}

export function createGridComparison() {
  const card=document.createElement('details');
  card.id='grid-arm-comparison';
  const title=document.createElement('summary');
  title.textContent='BTC-Grid · Fest, adaptiv und KI';
  const body=document.createElement('div');
  card.append(title,body);
  card.addEventListener('toggle',async()=>{
    if(!card.open)return;
    try {
      const url=source.replace('okx-demo-pilot.json','btc-grid-paper.json');
      const response=await fetch(url,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(10000),headers:{Accept:'application/vnd.github.raw+json'}});
      if(!response.ok)throw Error('report');
      const data=await response.json();
      const names={fixed:'A · Fest',adaptive:'B · Adaptiv',model:'C · KI-Filter'};
      const rows=Object.entries(names).map(([key,label])=>{
        const a=data.accounts[key];
        if(!Number.isFinite(a.equity)||!Number.isSafeInteger(a.fills))throw Error('account');
        const row=document.createElement('p');
        const value=document.createElement('strong');
        value.textContent=a.equity.toLocaleString('de-AT',{minimumFractionDigits:2})+' USDT';
        value.className=a.equity>1000?'paper-gain':a.equity<1000?'paper-loss':'';
        row.append(label+' · ',value,' · '+a.fills+' Ausführungen');
        if (Number.isFinite(a.vsHold)) {
          const relative = document.createElement('small');
          relative.textContent = a.vsHold.toLocaleString('de-AT', {
            signDisplay:'exceptZero',minimumFractionDigits:2,maximumFractionDigits:2
          })+' USDT gegenüber Halten';
          relative.className = a.vsHold>0?'paper-gain':a.vsHold<0?'paper-loss':'';
          row.append(document.createElement('br'),relative);
        }
        return row;
      });
      const stamp=document.createElement('small');
      const phase={planned:'Geplant',running:'Im Test',final:'Beendet'}[data.phase];
      stamp.textContent=(phase?phase+' · ':'')+'Stand '+new Date(data.asOf).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien · '+data.bars+' bewertete Viertelstunden';
      body.replaceChildren(rows[0],renderFibFillComparison(report),...rows.slice(1),stamp);
    } catch {body.textContent='Grid-Bericht derzeit nicht abrufbar.';}
  });
  return card;
}

// These two historical OKX orders predate the journal's trigger-side field.
const reconstructedExits = new Map([
  ['15m|1796001300000|sell', ['4144107363115319296','sl']],
  ['15m|1796079600000|buy', ['4146680527380922368','tp']]
]);

export function fib15mFillComparison(report) {
  const papers = report.paper.filter(t => t.frame === '15m');
  const demos = report.demo.filter(t => t.frame === '15m');
  const closed = demos.filter(t => t.state === 'closed');
  const totals = {closed: closed.length, pairs: 0, paper: 0, demo: 0, stress: 0};
  const known = value => (typeof value === 'number' || typeof value === 'string' && value.trim() !== '') &&
    Number.isFinite(Number(value));
  for (const trade of closed) {
    const key = fibTradeIdentity(trade, '15m');
    const paper = matchFibDemo(trade, papers);
    if (!key || matchFibDemo(trade, demos) !== trade || paper?.state !== 'closed') continue;
    const trigger = trade.okxExitTrigger;
    const legacy = reconstructedExits.get(key);
    const side = trigger?.state === 'effective' ? trigger.actualSide : undefined;
    const exitType = side || (!trigger && legacy?.[0] === trade.exitOrder ? legacy?.[1] : undefined);
    if (exitType !== 'tp' && exitType !== 'sl') continue;
    const level = positivePrice(exitType === 'tp' ? trade.target : trade.stop);
    const exit = positivePrice(trade.exit);
    const entry = positivePrice(trade.fill);
    const size = positivePrice(report.valuation?.sizeBTC);
    const rate = report.valuation?.feeRate;
    if (!level || !exit || !entry || !size || !known(rate) || Number(rate) < 0 ||
        ![paper.net, trade.demoNetUSDC, trade.entryFeeUSDC, trade.exitFeeUSDC,
          trade.grossUSDC, trade.fundingUSDC].every(known)) continue;
    const direction = trade.side === 'buy' ? 1 : -1;
    // A changed lot size cannot safely be applied to an older fill.
    if (Math.abs(direction * (exit - entry) * size - Number(trade.grossUSDC)) > 1e-8) continue;
    const stressedExit = direction === 1 ? Math.min(exit, level) : Math.max(exit, level);
    totals.paper += Number(paper.net);
    totals.demo += Number(trade.demoNetUSDC);
    totals.stress += direction * (stressedExit - entry) * size + Number(trade.entryFeeUSDC)
      - stressedExit * size * Number(rate) + Number(trade.fundingUSDC);
    totals.pairs++;
  }
  return totals;
}

function renderFibFillComparison(report) {
  const result = fib15mFillComparison(report);
  const panel = document.createElement('section');
  panel.className = 'fib-fill-comparison';
  const heading = document.createElement('strong');
  heading.textContent = 'Fib 15 min · Nettovergleich';
  const coverage = document.createElement('small');
  coverage.textContent = result.pairs + ' von ' + result.closed + ' geschlossenen Demo-Trades vergleichbar';
  const grid = document.createElement('div');
  grid.className = 'fib-fill-grid';
  for (const [label, value, currency] of [
    ['Paper', result.paper, 'USD'], ['OKX-Demo', result.demo, 'USDC'], ['Belastungstest', result.stress, 'USDC']
  ]) {
    const metric = document.createElement('div');
    const caption = document.createElement('small');
    caption.textContent = label;
    const total = document.createElement('strong');
    total.textContent = result.pairs ? value.toLocaleString('de-AT', {
      minimumFractionDigits: 5, maximumFractionDigits: 5, signDisplay: 'exceptZero'
    }) + ' ' + currency : '—';
    total.className = value > 0 ? 'paper-gain' : value < 0 ? 'paper-loss' : '';
    metric.append(caption, total);
    grid.append(metric);
  }
  const note = document.createElement('small');
  note.textContent = 'Gleiche Trades. Im Belastungstest sind bessere Ausstiege auf Stop oder Ziel begrenzt. Einstieg, Funding und schlechtere Fills folgen der Demo.';
  panel.append(heading, coverage, grid, note);
  return panel;
}

export function createFibComparison(archiveCard) {
  const card=document.createElement('section');
  card.className='card';
  card.id='fib-bots';
  const title=document.createElement('h2');
  title.textContent=archiveCard?'OKX Fib 15 min · Demo und Paper':'Fibonacci-Bots · OKX-Demo und Paper';
  if(archiveCard)card.classList.add('fib-focus');
  const archiveBody=document.createElement('div');
  if(archiveCard){
    archiveCard.id='archived-fib-bots';
    archiveCard.className='card';
    const archivedTitle=document.createElement('h3');
    archivedTitle.textContent='OKX Fib · 30 min, 1 h und 4 h';
    archiveCard.append(archivedTitle,archiveBody);
  }
  const body=document.createElement('div');
  const style=document.createElement('style');
  style.textContent=`
    :is(#fib-bots,#archived-fib-bots) details[data-frame]{margin:6px 0;padding:0;border:1px solid #304054;background:#111a28;border-radius:12px;overflow:hidden}
    :is(#fib-bots,#archived-fib-bots) summary{cursor:pointer}
    :is(#fib-bots,#archived-fib-bots) .fib-head{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 10px;padding:10px 12px;min-height:44px;text-transform:none;letter-spacing:normal}
    :is(#fib-bots,#archived-fib-bots) .fib-head::-webkit-details-marker{display:none}
    :is(#fib-bots,#archived-fib-bots) .fib-frame{display:flex;align-items:center;gap:7px;color:#edf3fa;font-size:1rem}
    :is(#fib-bots,#archived-fib-bots) .fib-frame::before{content:'▸';color:#91a3bb;font-size:.8rem}
    :is(#fib-bots,#archived-fib-bots) [data-frame][open]>.fib-head .fib-frame::before{content:'▾'}
    :is(#fib-bots,#archived-fib-bots) .fib-signal{justify-self:start;font-size:.78rem;font-weight:650;padding:2px 8px;border-radius:5px;color:#c2cedd;background:#243144}
    :is(#fib-bots,#archived-fib-bots) .fib-signal[data-side=buy]{color:#a6d9ff;background:#183650}
    :is(#fib-bots,#archived-fib-bots) .fib-signal[data-side=sell]{color:#dec3ff;background:#362746}
    :is(#fib-bots,#archived-fib-bots) .fib-pl{grid-column:2;grid-row:1 / 3;text-align:right;color:#d5e0ed;font-variant-numeric:tabular-nums;font-weight:650}
    :is(#fib-bots,#archived-fib-bots) .fib-pl small{display:block;font-weight:400;color:#acbbce}
    :is(#fib-bots,#archived-fib-bots) .paper-gain{color:#86edbc} :is(#fib-bots,#archived-fib-bots) .paper-loss{color:#ffadad}
    :is(#fib-bots,#archived-fib-bots) .fib-note{grid-column:1 / -1;color:#bfdaef;font-size:.85rem}
    :is(#fib-bots,#archived-fib-bots) .fib-alert{color:#ffd18b}
    :is(#fib-bots,#archived-fib-bots) .fib-info{padding:0 12px 10px}
    :is(#fib-bots,#archived-fib-bots) .fib-info p{margin:0;padding:5px 0;font-size:.86rem;line-height:1.35;color:#afbed1}
    :is(#fib-bots,#archived-fib-bots) .fib-info strong:not([class]){color:#e1eaf4}
    :is(#fib-bots,#archived-fib-bots) .fib-audit{margin:5px 0 0;border:none;border-top:1px solid #304054;border-radius:0;background:transparent}
    :is(#fib-bots,#archived-fib-bots) .fib-audit>summary{padding:10px 0;font-size:.86rem;color:#abc9e6}
    #fib-bots .fib-fill-comparison{padding:10px 14px;display:grid;gap:6px;border-bottom:1px solid #304054}
    #fib-bots .fib-fill-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
    #fib-bots .fib-fill-grid>div{display:grid;gap:3px;padding:6px;background:#172231;border-radius:6px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
    #fib-bots .fib-fill-comparison small{color:#bfccdc}
    #fib-bots.fib-focus:has(details[data-frame]){padding:0}
    #fib-bots.fib-focus:has(details[data-frame])>h2{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap;margin:0}
    #fib-bots.fib-focus details[data-frame]{border:0;margin:0;background:transparent}
    #fib-bots.fib-focus .fib-head{padding:12px 14px;grid-template-columns:minmax(0,1fr) auto;gap:4px 8px;line-height:1.35}
    #fib-bots.fib-focus .fib-frame{grid-column:1;grid-row:1;font-size:1rem}
    #fib-bots.fib-focus .fib-frame::before{display:none}
    #fib-bots.fib-focus .fib-pl{grid-column:1;grid-row:3;justify-self:start;display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;text-align:left;font-size:.88rem}
    #fib-bots.fib-focus .fib-pl small{font-size:.8rem}
    #fib-bots.fib-focus .fib-head::after{content:'▸';grid-column:2;grid-row:1;align-self:center;color:#acbbce}
    #fib-bots.fib-focus details[open]>.fib-head::after{content:'▾'}
    #fib-bots.fib-focus .fib-signal{grid-column:1;grid-row:2;background:none;padding:0}
    #fib-bots.fib-focus .fib-head:focus-visible{outline:2px solid #a6d9ff;outline-offset:-3px}
    #fib-bots.fib-focus .fib-info>.fib-note{display:block}
  `;
  card.append(style,title,body);
  let loading=false;
  body.textContent='Botstatus wird geladen …';
  let lastView='';
  async function refresh(){
    if (!card.isConnected || document.hidden || !card.getClientRects().length || loading) return;
    loading=true;
    try {
      const res=await fetch(source.replace('okx-demo-pilot.json','fib-demo.json'),{
        headers:{Accept:'application/vnd.github.raw+json'},cache:'no-store',credentials:'omit',
        signal:AbortSignal.timeout(10000)
      });
      if (!res.ok) throw Error('report');
      const report=await res.json();
      if (!Number.isFinite(report.asOf)) throw Error('timestamp');
      const fingerprint=report.asOf+'-'+Math.floor((Date.now()-report.asOf)/60000);
      if(fingerprint===lastView)return;
      const num=value=>value!=null && value!=='' && Number.isFinite(Number(value))?Number(value):NaN;
      const fmt=(v,places=4)=>Number.isFinite(v)?v.toLocaleString('de-AT',{maximumFractionDigits:places}):'—';
      const signed=v=>(v>0?'+':'')+fmt(v,6);
      const side=t=>t.side==='buy'?'Long':'Short';
      const states={filled:'Einstieg bestätigt',closed:'Geschlossen',reserved:'Bestätigung ausständig',
        rejected:'Abgelehnt',unfilled:'Ohne Ausführung'};
      const mark=report.valuation;
      const previous=selector=>[...body.querySelectorAll(selector),...archiveBody.querySelectorAll(selector)];
      const expanded=new Set(previous('details[data-frame][open]').map(item=>item.dataset.frame));
      const expandedAudits=new Set(previous('.fib-audit[open]').map(item=>item.closest('[data-frame]').dataset.frame));
      const expandedSignals=new Set(previous('details[data-signal-bar][open]').map(item=>
        item.closest('[data-frame]').dataset.frame+'-'+item.dataset.signalBar));
      const rows=['15m','30m','1H','4H'].map(frame=>{
        const focused=Boolean(archiveCard)&&frame==='15m';
        const card=document.createElement('details');
        card.dataset.frame=frame;
        card.open=expanded.has(frame);
        const head=document.createElement('summary');
        const observation=report.frames[frame];
        const signal={buy:'Long-Signal',sell:'Short-Signal',wait:'Wartet auf Signal'}[observation.signal];
        const demo=report.demo.filter(t=>t.frame===frame);
        const last=demo.at(-1);
        const paper=report.paper.filter(t=>t.frame===frame);
        const open=paper.find(t=>t.state==='open');
        const closed=paper.filter(t=>t.state==='closed');
        const realized=closed.reduce((sum,t)=>sum+num(t.net),0);
        const demoClosed=demo.filter(t=>t.state==='closed');
        const afterFees=demoClosed.reduce((sum,t)=>sum+num(t.afterFees),0);
        const pendingFunding=demoClosed.filter(t=>t.demoNetUSDC==null).length;
        const demoNet=demoClosed.reduce((sum,t)=>sum+num(t.demoNetUSDC),0);
        const frameMinutes={'15m':15,'30m':30,'1H':60,'4H':240}[frame];
        const interval=frameMinutes*60000;
        const closeMs=Number.isSafeInteger(observation.bar)?observation.bar+interval:null;
        const graceMs=5*60000;
        const overdue=closeMs!==null&&Date.now()>=closeMs+interval+graceMs;
        const measured=closeMs!==null&&Number.isSafeInteger(observation.firstScannedAt)&&observation.firstScannedAt>=closeMs;
        const delay=measured?observation.firstScannedAt-closeMs:null;
        const stale=Date.now()-report.asOf>35*60000;
        const uncertain=last?.state==='reserved'||last?.state==='rejected';
        head.className='fib-head';
        const info=document.createElement('div');
        info.className='fib-info';
        const audit=document.createElement('details');
        audit.className='fib-audit';
        audit.open=expandedAudits.has(frame);
        const auditTitle=document.createElement('summary');
        auditTitle.textContent='Prüfdetails & Verlauf';
        audit.append(auditTitle);
        card.append(head,info);
        function line(label,value,tone=0,parent=audit){
          const row=document.createElement('p');
          const strong=document.createElement('strong');
          strong.textContent=value;
          if(tone)strong.className=tone>0?'paper-gain':'paper-loss';
          row.append(label+' · ',strong);
          parent.append(row);
        }
        const exitPair=latestMatchedFibExit(paper,demo,frame);
        const exitDetail=exitPair
          ?'Paper-Ausstieg '+fmt(exitPair.paperExit,2)+' USD · bestätigter OKX-Demo-Fill '+
            fmt(exitPair.demoFill,2)+' USD · Differenz '+signed(exitPair.differenceBps)+
            ' Basispunkte '+(exitPair.differenceBps<0?'(ungünstiger)':exitPair.differenceBps>0?'(günstiger)':'(gleich)')+
            ' · Preisabweichung, kein gemessener Trigger-/Slippagegrund'
          :'Paper-Ausstieg Unbekannt · bestätigter OKX-Demo-Fill Unbekannt · Differenz Unbekannt'+
            ' · keine eindeutige gültige geschlossene Paarung; kein gemessener Trigger-/Slippagegrund';
        line('Letzter eindeutig gematchter geschlossener Ausstieg',exitDetail,
          exitPair?.differenceBps||0,info);
        const currentOrder=matchFibDemo(
          {frame,bar:observation.bar,side:observation.signal},report.demo);
        if(Number.isSafeInteger(observation.bar)){
          const close=new Date(observation.bar+frameMinutes*60000);
          line('Ausgewerteter Kerzenschluss',close.toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien');
        }
        if(measured)line('Erste Auswertung',new Date(observation.firstScannedAt).toLocaleTimeString('de-AT',{timeZone:'Europe/Vienna'})+
          ' Wien · '+Math.floor(delay/60000)+' min '+Math.floor(delay/1000)%60+' s nach Schluss');
        const delays=observation.scanDelaysMs;
        if(Array.isArray(delays)&&delays.length>0&&delays.length<=24&&
           delays.every(ms=>ms===null||(Number.isSafeInteger(ms)&&ms>=0))){
          const timely=delays.filter(ms=>ms!==null&&ms<graceMs).length;
          const skipped=delays.filter(ms=>ms===null).length;
          line('Scanverlauf ('+delays.length+' Kerzenschlüsse)',timely+' unter 5 min · '+
            (delays.length-timely-skipped)+' verzögert · '+skipped+' übersprungen');
        }

        const gap=observation.lastScanGap;
        if(gap&&[gap.missed,gap.checked,gap.unavailable,gap.longs,gap.shorts].every(n=>Number.isSafeInteger(n)&&n>=0)&&
           gap.missed===gap.checked+gap.unavailable&&gap.longs+gap.shorts<=gap.checked&&Number.isSafeInteger(gap.throughBar)){
          const until=new Date(gap.throughBar+frameMinutes*60000).toLocaleString('de-AT',{timeZone:'Europe/Vienna'});
          line('Letzte Prüflücke',gap.missed+' Kerzen bis '+until+' Wien · '+gap.checked+' nachträglich geprüft · '+gap.unavailable+' ohne ausreichende Historie');
          line('Nachträgliche Setups',gap.longs+' Long · '+gap.shorts+' Short · nur Auswertung');
        }
        if(observation.decision)line('Einstiegsentscheidung',observation.decision);
        if(currentOrder)line('Order zur Signalkerze',states[currentOrder.state]);
        if(currentOrder?.fill)line('Bestätigter Einstieg',currentOrder.fill+' USD');
        if(currentOrder?.exit)line('Bestätigter Ausstieg',currentOrder.exit+' USD');
        const latestSignal=paper.at(-1);
        if(latestSignal){
          const evidence=fibExitEvidence(latestSignal,report.demo,interval);
          const order=evidence.order;
          const stamp=ms=>new Date(ms).toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' Wien';
          const trace=document.createElement('details');
          const summary=document.createElement('summary');
          summary.textContent='Verlauf des letzten Paper-Signals';
          trace.append(summary);
          const entries=document.createElement('ol');
          const add=text=>{const item=document.createElement('li');item.textContent=text;entries.append(item);};
          add('Signal am Kerzenschluss · '+stamp(latestSignal.bar+frameMinutes*60000)+' · '+side(latestSignal));
          const quote=latestSignal.firstEntryQuote;
          if(quote&&Number.isSafeInteger(quote.time)&&num(quote.bid)>0&&num(quote.ask)>=num(quote.bid)&&num(latestSignal.entry)>0){
            const long=latestSignal.side==='buy';
            const price=num(long?quote.ask:quote.bid);
            const adverse=(long?1:-1)*(price/num(latestSignal.entry)-1)*10000;
            add('Erster OKX-'+(long?'Briefkurs':'Geldkurs')+' · '+fmt(price,2)+' USD um '+stamp(quote.time)+
              ' · '+fmt(Math.abs(adverse),2)+' Basispunkte '+(adverse>0?'ungünstiger':adverse<0?'günstiger':'Abweichung')+' gegenüber Paper-Einstieg');
          }
          for(const event of latestSignal.decisions||[])add('Im Bericht um '+stamp(event.reportedAt)+' · '+event.reason);
          if(latestSignal.state==='closed'){
            add('Paper-Ausstieg · '+(evidence.paperCandleAt?stamp(evidence.paperCandleAt):'Kerzenzeit unbekannt')+
              ' · '+(evidence.paperReason||'Entscheidungsgrund unbekannt'));
          }else add('Paper-Ausstieg · '+(latestSignal.state==='open'?'noch offen':'Unbekannt'));
          if(!order)add('Keine zugehörige Demoorder im Journal');
          else{
            if(order.reservedAt)add('Order reserviert · '+stamp(order.reservedAt));
            if(order.fill)add('Einstieg bestätigt · '+order.fill+' USD'+(order.entryFillAt?' · '+stamp(order.entryFillAt):''));
            if(order.exit)add('Ausstieg bestätigt · '+order.exit+' USD'+(order.exitFillAt?' · '+stamp(order.exitFillAt):''));
            if(order.state==='closed'){
              add('Ergebnis nach Handelsgebühren · '+signed(num(order.afterFees))+' USDC');
              if(order.demoNetUSDC==null)add('Funding-Abgleich offen');
              else add('Funding '+signed(num(order.fundingUSDC))+' USDC · Netto '+signed(num(order.demoNetUSDC))+' USDC');
            }
            if(!['filled','closed'].includes(order.state))add('Orderstatus · '+(states[order.state]||'Unbekannt'));
          }
          add('Konfigurierte OKX-Schwellen · '+(evidence.configuredLevels.join(' · ')||'Unbekannt'));
          add('OKX-Triggerbeleg · '+(evidence.triggerDetails.join(' · ')||'Unbekannt'));
          add('OKX-Ausstiegsfill · '+(evidence.fillPrice!=null?evidence.fillPrice+' USD':'Unbekannt')+
            ' · '+(evidence.fillTime?stamp(evidence.fillTime):'Zeit unbekannt'));
          trace.dataset.signalBar=String(latestSignal.bar);
          trace.open=expandedSignals.has(frame+'-'+latestSignal.bar);
          trace.append(entries);audit.append(trace);
        }
        if(last?.state==='reserved')line('Orderabgleich','Bestätigung ausständig · weitere Einstiege gesperrt');
        if(last)line('Letzte Demoorder',states[last.state]+' · '+side(last));
        if(demoClosed.length)line('Demo realisiert nach Handelsgebühren',signed(afterFees)+' USDC · '+demoClosed.length+' geschlossen',afterFees);
        if(demoClosed.length)line('Demo netto inkl. Funding',pendingFunding?'Offen · Funding-Beleg fehlt bei '+pendingFunding+(pendingFunding===1?' Abschluss':' Abschlüssen'):signed(demoNet)+' USDC',pendingFunding?0:demoNet);
        if(last?.fill)line('Demo-Einstieg / Stop / Ziel',[last.fill,last.stop,last.target].map(x=>fmt(num(x))).join(' / ')+' USD');
        const floating=open?(open.side==='buy'?1:-1)*(num(mark?.price)-num(open.entry))*num(mark?.sizeBTC)-
          (num(mark?.price)+num(open.entry))*num(mark?.sizeBTC)*num(mark?.feeRate):0;
        const equity=paper.some(t=>t.state==='data_gap')?NaN:1000+realized+floating;
        const name=document.createElement('strong');
        name.className='fib-frame';
        name.textContent=focused?'OKX Fib · 15 min':frame.replace('H',' h').replace('m',' min');
        const badge=document.createElement('span');
        badge.className='fib-signal';
        badge.dataset.side=observation.signal;
        badge.textContent=focused?(signal||'Signal unbekannt'):'Signal · '+(signal==='Wartet auf Signal'?'Warten':signal||'Unbekannt');
        const result=document.createElement('span');
        result.className='fib-pl'+(equity>1000?' paper-gain':equity<1000?' paper-loss':'');
        const plLabel=document.createElement('small');
        plLabel.textContent=open && !closed.length?'Paper-PnL offen':'Paper-PnL gesamt';
        result.title=Number.isFinite(equity)?signed(equity-1000)+' USDC':'Paper-PnL unbekannt';
        result.append(plLabel,Number.isFinite(equity)?(equity-1000).toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2,signDisplay:'exceptZero'})+' USDC':'Unbekannt');
        head.append(name,result,badge);
        const activeDemo=demo.findLast(t=>t.state==='filled'||t.state==='reserved');
        const warning=stale?'Bericht veraltet':overdue?'Neue Kerze ausständig':delay>=graceMs?'Verzögert geprüft':'';
        const demoStatus=activeDemo?'OKX-Demo · '+side(activeDemo)+' · '+states[activeDemo.state]:
          uncertain?'OKX-Demo · Order abgelehnt':'OKX-Demo · keine offene Position';
        card.dataset.waiting=String(observation.signal==='wait' && !open && !activeDemo && !uncertain && !warning);
        for(const [text,alert] of [[warning,true],[demoStatus,uncertain],
          [open?'Paper · '+side(open)+' offen':'Paper · keine Position',false]]){
          if(!text)continue;
          const status=document.createElement('small');
          status.className='fib-note'+(alert?' fib-alert':'');
          status.textContent=text;
          if(open && closed.length && text.startsWith('Paper ·') && Number.isFinite(floating)){
            status.append(' · '+floating.toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2,signDisplay:'exceptZero'})+' USDC offen');
          }
          const showInHead=!focused||alert||(text===demoStatus?Boolean(activeDemo):Boolean(open));
          (showInHead?head:info).append(status);
        }
        line('Modellkonto',fmt(equity,6)+' USDC',equity-1000,info);
        if(closeMs!==null)line('Kerzenschluss',new Date(closeMs).toLocaleTimeString('de-AT',{timeZone:'Europe/Vienna',hour:'2-digit',minute:'2-digit'})+' Wien',0,info);
        if(closed.length)line('Paper realisiert',signed(realized)+' USDC · '+closed.length+' geschlossen',realized);
        if(open){
          line('Paper-Einstieg / Stop / Ziel',[open.entry,open.stop,open.target].map(x=>fmt(num(x))).join(' / ')+' USD');
          line('Paper offen inkl. geschätzter Gebühren',signed(floating)+' USDC',floating);
          if(mark)line('BTC am 15-min-Schluss',fmt(num(mark.price))+' USD · '+new Date(mark.closeMs).toLocaleTimeString('de-AT',{timeZone:'Europe/Vienna'}));
        }
        const paired=closed.filter(t=>t.breakEven1R?.state==='closed'&&
          Number.isFinite(num(t.net))&&Number.isFinite(num(t.breakEven1R.net)));
        if(paired.length){
          const delta=paired.reduce((sum,t)=>sum+num(t.breakEven1R.net)-num(t.net),0);
          line('Paper-Test · Stopp auf Einstieg nach 1R',
            signed(delta)+' USDC gegenüber festem Stopp · '+paired.length+' abgeschlossene Paare',delta);
        }
        const trendSample=closed.filter(t=>typeof t.higherTrendPass==='boolean'&&Number.isFinite(num(t.net)));
        if(trendSample.length){
          const skipped=trendSample.filter(t=>!t.higherTrendPass);
          const delta=-skipped.reduce((sum,t)=>sum+num(t.net),0);
          line('Paper-Test · Trendfilter beim Einstieg',signed(delta||0)+' USDC gegenüber allen getesteten Einstiegen · '+
            skipped.length+' von '+trendSample.length+' ausgelassen',delta);
        }
        const timed=closed.filter(t=>t.fourBarExit?.state==='closed'&&
          Number.isFinite(num(t.net))&&Number.isFinite(num(t.fourBarExit.net)));
        if(timed.length){
          const delta=timed.reduce((sum,t)=>sum+num(t.fourBarExit.net)-num(t.net),0);
          line('Paper-Test · Verlust nach vier Kerzen',signed(delta)+' USDC gegenüber festem Ausstieg · '+
            timed.filter(t=>t.fourBarExit.early).length+' von '+timed.length+' früher beendet',delta);
        }
        info.append(audit);
        return card;
      });
      const stamp=document.createElement('small');
      stamp.textContent=(Date.now()-report.asOf>35*60000?'Stand veraltet · ':'')+'Letzte Prüfung '+new Date(report.asOf).toLocaleString('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})+' Wien';
      const active=(body.contains(document.activeElement)||archiveBody.contains(document.activeElement))?document.activeElement:null;
      const focusFrame=active?.closest('[data-frame]')?.dataset.frame;
      const focusSignal=active?.closest('[data-signal-bar]')?.dataset.signalBar;
      const focusAudit=active?.closest('.fib-audit');
      if(archiveCard){
        rows[0].querySelector('.fib-info').prepend(stamp);
        body.replaceChildren(rows[0],renderFibFillComparison(report));
        archiveBody.replaceChildren(...rows.slice(1));
      }else{
        body.replaceChildren(...rows,stamp);
      }
      const openFrames=new Set([...report.demo.filter(t=>t.state==='filled'),
        ...report.paper.filter(t=>t.state==='open')].map(t=>t.frame));
      card.dataset.openPosition=String(archiveCard?openFrames.has('15m'):openFrames.size>0);
      card.dataset.riskLabel=title.textContent;
      card.dataset.riskAt=String(report.asOf);
      card.dataset.riskStale=String(Date.now()-report.asOf>35*60000);
      if(archiveCard){
        const open=[...openFrames].filter(frame=>frame!=='15m');
        archiveCard.dataset.openPosition=String(open.length>0);
        archiveCard.dataset.riskLabel='OKX Fib · '+open.join(', ')+' · Demo/Paper';
        archiveCard.dataset.riskStale=card.dataset.riskStale;
        archiveCard.dataset.riskAt=card.dataset.riskAt;
      }
      card.dispatchEvent(new Event('fib-positions'));
      if(focusFrame){
        const row=rows.find(item=>item.dataset.frame===focusFrame);
        const trace=row?.querySelector('[data-signal-bar]');
        const owner=focusSignal&&trace?.dataset.signalBar===focusSignal?trace:focusAudit?row?.querySelector('.fib-audit'):row;
        owner?.querySelector('summary')?.focus({preventScroll:true});
      }
      lastView=fingerprint;
    } catch {
      lastView='';
      card.dataset.riskStale='true';
      if(archiveCard)archiveCard.dataset.riskStale='true';
      body.textContent=archiveBody.textContent='Fibonacci-Bericht derzeit nicht abrufbar.';
      card.dispatchEvent(new Event('fib-positions'));
    }
    finally {loading=false;}
  }
  new IntersectionObserver(entries=>{if(entries.some(item=>item.isIntersecting))void refresh();}).observe(card);
  setInterval(refresh,60000);
  return card;
}

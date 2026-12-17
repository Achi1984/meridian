const branch = 'paper-dashboard-data';
const repo = 'https://github.com/Achi1984/meridian';
const content = 'https://raw.githubusercontent.com/Achi1984/meridian/' + branch + '/';
const journal = 'whale-copy-forward.json';
const names = {direct:'Direktkopie', trend:'Trendfilter'};
const seed = '0x5d2822d7cf7f3aeefa3b92826645b5838b75caca';
const stamp = new Intl.DateTimeFormat('de-AT', {timeZone:'Europe/Vienna',dateStyle:'short',timeStyle:'medium'});
const money = new Intl.NumberFormat('de-AT', {minimumFractionDigits:2,maximumFractionDigits:2});
const signed = new Intl.NumberFormat('de-AT', {maximumFractionDigits:5});
const reasons = {hold:'Position unverändert', flat:'Keine Position', preexisting:'Bestehende Position übersprungen',
  gap:'Positionsverlauf lückenhaft', unqualified:'Wallet ohne Freigabe', delayed:'Signal verspätet oder Kurs fehlt',
  trend_unconfirmed:'Trend bestätigt den Einstieg nicht', insufficient_depth:'Orderbuchtiefe zu gering',
  filled:'Papierorder ausgeführt', capacity:'Kontolimit erreicht', quote_missing:'Kurs fehlt'};
const actions = {open:'Einstieg',close:'Ausstieg',flip:'Richtungswechsel',add:'Aufstockung',reduce:'Teilabbau'};
const validReceipt = name => typeof name === 'string' && /^\d+(?:-retry)?\.json$/.test(name);
const receiptURL = name => repo+'/blob/'+branch+'/whale-copy-receipts/'+name;
const count = n => Number.isSafeInteger(n) && n >= 0;
const describe = codes => (codes || []).map(code=>reasons[code] || 'Entscheidung unklar').join(' · ');
function node(tag,text) {
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  return el;
}
function link(label,url) {
  const el=node('a',label);
  el.href=url;
  return el;
}

export function walletSnapshot(state, receipt, now=Date.now()) {
  if(state.version!==1 || !Number.isSafeInteger(state.checkedAt) || state.checkedAt>now ||
     receipt.observedAt!==state.checkedAt || !receipt.observations || !Array.isArray(receipt.errors) ||
     !Array.isArray(state.discovery?.panel) || !validReceipt(state.receiptFile)) throw Error('journal');
  const sampled=Object.keys(receipt.observations).length;
  const panel=state.discovery.panel;
  const seen=panel.filter(wallet=>Object.hasOwn(receipt.observations,wallet)).length;
  const notes=[];
  if(now-state.checkedAt>15*60000) notes.push('Stand veraltet');
  const gaps=[];
  if(!receipt.seedSampled) gaps.push('Ausgewählte Wallet fehlt');
  if(!receipt.quote) gaps.push('BTC-Kurs fehlt');
  else if(!Number.isSafeInteger(receipt.quote.at) || receipt.quote.at>state.checkedAt ||
          state.checkedAt-receipt.quote.at>30000) gaps.push('BTC-Kurs zeitlich ungültig');
  if(seen<panel.length) gaps.push((panel.length-seen)+' Wallet-Abrufe ausständig');
  // A gap only matters for wallets that are copied (seed or paper-eligible); fast two-way trading of a
  // merely observed wallet between two polls is expected and not a data problem of the copy test.
  const copied=w=>w===seed||state.discovery.candidates?.[w]?.paperEligible===true;
  if(Object.entries(receipt.observations).some(([w,s])=>s.gap&&copied(w))) gaps.push('Positionsverlauf lückenhaft');
  if(receipt.errors.length && !gaps.length) gaps.push('Abruffehler im Beleg');
  if(gaps.length) notes.push('Datenlücke');
  const candidates=state.discovery.candidates;
  const eligibilityKnown=panel.every(w=>typeof candidates?.[w]?.paperEligible==='boolean');
  const inTest=eligibilityKnown ? panel.filter(w=>candidates[w].paperEligible).length : null;
  for(const key of Object.keys(names)) {
    const a=state.summary?.[key];
    if(!a || ![a.equity,a.realizedNet,a.openNet].every(Number.isFinite) ||
       Math.abs(1000+a.realizedNet+a.openNet-a.equity)>0.00001 ||
       ![a.open,a.closed,a.missingFunding].every(count)) throw Error('account');
  }
  const h=state.signalHistory;
  if(h && (!count(h.entries)||!count(h.timely)||h.timely>h.entries)) throw Error('signals');
  const sample=receipt.observations[seed];
  let baseline='Ausgewählte Wallet ohne Beobachtung';
  if(sample){
    const qty=Number(sample.qty);
    if(!Number.isFinite(qty)) throw Error('position');
    baseline='Ausgewählte Wallet '+(qty===0?'ohne BTC-Position':(qty>0?'long':'short')+' mit '+signed.format(Math.abs(qty))+' BTC');
    if(sample.decision?.action==='hold') baseline+=' · Position unverändert';
  }
  return {sampled,seen,inTest,gaps,total:panel.length,status:notes.join(' · ') || 'Aktuell',baseline};
}

async function load() {
  const options={cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(15000)};
  const read=async file=>{
    const response=await fetch(content+file,options);
    if(!response.ok) throw Error('fetch');
    return response;
  };
  const state=await (await read(journal)).json();
  if(!validReceipt(state.receiptFile)) throw Error('receipt');
  const bytes=await (await read('whale-copy-receipts/'+state.receiptFile)).arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
  if(hash!==state.receiptSHA256) throw Error('digest');
  return [state,JSON.parse(new TextDecoder().decode(bytes))];
}

function candidateReason(c) {
  if(c?.paperEligible) return c.origin==='user_selected'?'Manuell für den Kopiertest ausgewählt':'Auswahlkriterien erfüllt';
  if(c?.screenError) {
    if(c.screenError.reason?.includes('429')) return 'Abruflimit erreicht';
    if(c.screenError.reason?.includes('budget exceeded')) return 'Historie im Abruflimit unvollständig';
    return 'Historie konnte nicht vollständig geprüft werden';
  }
  const e=c?.evidence;
  if(!e) return 'Prüfbeleg fehlt';
  if(e.positionDiscontinuities) return 'Lücken im Positionsverlauf';
  if(e.completedCycles<5) return 'Weniger als fünf abgeschlossene Handelszyklen';
  if(e.distinctClosingDays<2) return 'Abschlüsse an weniger als zwei Tagen';
  if(e.netExBestUSDC<=0) return 'Ohne besten Zyklus kein positiver Nettogewinn';
  if(e.bestShareOfPositiveNet>0.5) return 'Gewinne zu stark auf einen Zyklus konzentriert';
  return 'Derzeit ohne Freigabe';
}

function pnl(label,value) {
  const row=node('div'), amount=node('b',(value>0?'+':'')+money.format(value));
  amount.dataset.tone=value>0?'gain':value<0?'loss':'neutral';
  row.className='wc-pnl';
  row.append(node('span',label),amount);
  return row;
}
function render(root,state,receipt) {
  const model=walletSnapshot(state,receipt);
  const expanded=root.querySelector('details')?.open || false;
  const focused=root.contains(document.activeElement)?document.activeElement:null;
  const title=node('h2','BTC-Wallets · Papierhandel');
  const elapsed=Math.floor((Date.now()-state.checkedAt)/60000);
  const status=node('p',elapsed===0?'Beobachtung vor weniger als 1 Min.':'Beobachtung vor '+elapsed+' Min.');
  status.className='wc-status';
  if(model.status!=='Aktuell'){
    status.dataset.tone='warn';
    status.append(' · '+[...(model.status.includes('veraltet')?['Stand veraltet']:[]),...model.gaps].join(' · '));
  }
  const coverage=node('p',model.seen+' beobachtet · '+(model.inTest===null?'Freigaben unbekannt':model.inTest+' im Kopiertest'));
  coverage.className='wc-coverage';
  const grid=node('div');grid.className='wc-accounts';
  for(const [key,name] of Object.entries(names)) {
    const a=state.summary[key], col=node('section');
    col.append(node('h3',name),node('strong',money.format(a.equity)+' USDT'),
      pnl('Gewinn/Verlust realisiert',a.realizedNet),pnl('Gewinn/Verlust offen',a.openNet),
      node('small','Positionen '+a.open+' · Abschlüsse '+a.closed));
    if(a.missingFunding) {
      const warning=node('small',a.missingFunding+' Fundingbelege ausständig');
      warning.dataset.tone='warn';col.append(warning);
    }
    grid.append(col);
  }
  const h=state.signalHistory, event=h?.latest;
  const details=node('details');details.open=expanded;
  details.append(node('summary','Wallets und Belege'),node('p','Stand '+stamp.format(state.checkedAt)+' Wien · '+
    model.seen+'/'+model.total+' erfasst'+(model.sampled>model.seen?' · '+(model.sampled-model.seen)+' in Nachbeobachtung':'')));
  const list=node('ul');
  for(const w of state.discovery.panel) list.append(node('li',w.slice(0,6)+'…'+w.slice(-4)+' · '+candidateReason(state.discovery.candidates?.[w])));
  details.append(list,node('p',model.baseline));
  // Idle (no position, no close, no PnL in both books): one line instead of two empty columns.
  const idle=Object.keys(names).every(k=>{const a=state.summary[k];
    return a.open===0 && a.closed===0 && a.realizedNet===0 && a.openNet===0 && !a.missingFunding;});
  const books=idle?node('p',Object.values(names).join(' und ')+' · je '+
    money.format(state.summary[Object.keys(names)[0]].equity)+' USDT · noch keine Position, kein Abschluss'):grid;
  if(idle) books.className='wc-idle';
  const result=[title,coverage,status,books];
  if(event && validReceipt(event.receipt)){
    const delay=event.observedAt-event.eventAt;
    const label=actions[event.action] || 'Positionsänderung';
    const eventTime=Number.isSafeInteger(event.eventAt)?' · '+stamp.format(event.eventAt)+' Wien':'';
    result.push(node('p','Letzte Entscheidung · '+label+
      (Number.isFinite(delay) && delay>=0?' nach '+Math.round(delay/1000)+' Sek. erkannt':'')+eventTime));
    for(const [key,name] of Object.entries(names)) result.push(node('div',name+' · '+describe(event.decisions[key])));
    details.append(node('p',label+' · '+event.wallet.slice(0,6)+'…'+event.wallet.slice(-4)+
      ' · '+signed.format(event.before)+' → '+signed.format(event.after)+' BTC · '+stamp.format(event.eventAt)+' Wien'),
      link('Beleg zur letzten Entscheidung',receiptURL(event.receipt)));
  }else if(h) result.push(node('p','Noch kein neuer Einstieg beobachtet.'));
  else result.push(node('p','Signalverlauf noch nicht verfügbar.'));
  if(h?.entries>0) details.append(node('p',h.timely+' von '+h.entries+' beobachteten Einstiegen oder Richtungswechseln innerhalb von 2 Minuten erkannt.'));
  if(h?.first && validReceipt(h.first.receipt) && h.first.receipt!==event?.receipt)
    details.append(link('Erster Signalwechsel',receiptURL(h.first.receipt)));
  details.append(link('Beobachtungsbeleg',receiptURL(state.receiptFile)));
  root.replaceChildren(...result,details);
  if(focused) {
    const restore=focused.tagName==='SUMMARY'?details.querySelector('summary'):
      [...details.querySelectorAll('a')].find(a=>a.href===focused.href);
    restore?.focus({preventScroll:true});
  }
}

export function mountWalletDashboard(card) {
  const view=card.closest('.view'), app=card.closest('#app');
  const root=node('section');
  root.id='whale-copy'; root.className='card';
  const style=document.createElement('link');style.rel='stylesheet';
  style.href=new URL('./whale-copy-dashboard.css',import.meta.url).href;document.head.append(style);
  card.after(root);  // real Pionex bots first, paper trading below
  let busy=false,last=0,data=null,failed=false,follow=location.hash==='#whale-copy';
  const visible=()=>!document.hidden && !view?.hidden && !app?.hidden;
  function paint() {
    if(data) render(root,...data);
    else root.replaceChildren(node('h2','BTC-Wallets · Papierhandel'));
    if(failed) {
      const warning=node('p',data?'Abruf fehlgeschlagen · letzter bestätigter Stand angezeigt.':'Journal derzeit nicht verfügbar.');
      warning.dataset.tone='warn';root.append(warning);
    }
    else if(!data) root.append(node('p','Journal wird geladen …'));
  }
  async function refresh(){
    if(!visible()) return;
    if(follow){root.scrollIntoView({block:'start'});follow=false;}
    if(busy) return;
    if(last && Date.now()-last<60000){paint();return;}
    busy=true;
    try{
      const latest=await load();
      walletSnapshot(...latest);
      data=latest;failed=false;
    } catch {failed=true;}
    finally {busy=false;last=Date.now();if(visible()) paint();}
  }
  paint();
  const observer=new MutationObserver(refresh);
  for(const el of [view,app]) if(el) observer.observe(el,{attributes:true,attributeFilter:['hidden','class']});
  window.addEventListener('hashchange',()=>{follow=location.hash==='#whale-copy';refresh();});
  document.addEventListener('visibilitychange',refresh);
  setInterval(refresh,60000);
  refresh();
}
if(typeof document!=='undefined'){
  const card=document.getElementById('bot-read-root')?.closest('section.card');
  if(card && !document.getElementById('whale-copy')) mountWalletDashboard(card);
}

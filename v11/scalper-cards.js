// Fixed 1,000 USDT baseline per independent paper account (engine.Bot).
const names = {S1:'Orderflow', S2:'Liquidity Sweep', S3:'Momentum'};
const ids = Object.keys(names);
const stamp = new Intl.DateTimeFormat('de-AT', {
  timeZone:'Europe/Vienna', day:'2-digit', month:'2-digit',
  hour:'2-digit', minute:'2-digit', second:'2-digit', hourCycle:'h23'
});
const euro = n => new Intl.NumberFormat('de-DE',{minimumFractionDigits:n,maximumFractionDigits:n});
const money = euro(2), fine = euro(4);
const quantity = new Intl.NumberFormat('de-DE',{maximumFractionDigits:8});
const num = x => Math.abs(x)<.005 ? 0 : x;
const show = x => money.format(num(x));
const signed = x => (num(x)>0?'+':num(x)<0?'−':'')+show(Math.abs(x));
const price = x => x==null?'—':(x<100?fine:money).format(x);
const tone = x => num(x)>0?'up':num(x)<0?'down':'';
const count = n => Number.isSafeInteger(n) && n>=0;
const positive = n => Number.isFinite(n) && n>0;

const decisionReasons = new Map([
  ['Freigabe',['Risiko geprüft']],
  ['Beobachten',['Score unter 85']],
  ['Veto',['Kosten','Spread','Buchtiefe','Funding','Tageslimit','Position aktiv','Handelspause','Datenlücke']]
]);
const instrument = p => ['BTC','ETH','SOL'].includes(p?.symbol) && ['long','short'].includes(p.side);
const tradeLabel = p => p.symbol+(p.side==='long'?' LONG':' SHORT');

// All extensions are optional. A malformed diagnostic must not hide the three main accounts.
function sentinelSnapshot(s,asof) {
  const sh=s?.shadow;
  if(s?.mode!=='paper'||s.version!==1||!count(s.start)||s.start<1||s.start>asof||s.asof!==asof||
    !['Vorlauf','Bereit','Offen','Tageslimit','Datenstopp'].includes(s.state)||
    ![s.window,s.gaps,s.signals,s.approved,s.rejected,s.vetoes,s.trades,s.wins,
      sh?.trades,sh?.wins,sh?.open,sh?.skipped].every(count)||
    s.window>301||s.signals!==s.approved+s.rejected||s.vetoes>s.rejected||
    s.wins>s.trades||sh.wins>sh.trades||![s.equity,s.net,sh.net].every(Number.isFinite)||
    Math.abs(s.equity-1000-s.net)>=.01||!Array.isArray(s.recent)||s.recent.length>5||
    s.recent.length>s.signals) return null;
  const validTime=t=>count(t)&&t>=s.start&&t<=asof;
  const p=s.open;
  if(p!==null && (!instrument(p)||!positive(p.entry)||!validTime(p.ts))) return null;
  if(s.state==='Offen' && !p) return null;
  if(!s.recent.every((r,i)=>instrument(r)&&validTime(r.ts)&&(!i||r.ts<=s.recent[i-1].ts)&&
    count(r.score)&&r.score<=100&&decisionReasons.get(r.decision)?.includes(r.reason))) return null;
  return s;
}

function depthSnapshot(m) {
  const d=m.depth;
  if(d?.version!==1||d.start!==m.start||d.asof!==m.asof||typeof d.baseMarked!=='boolean'||
    !['Vorlauf','Bereit','Limit aktiv','Offen','Tageslimit','Datenstopp','Warten'].includes(d.state)||
    ![d.trades,d.wins,d.partialExits,d.reduced,d.skipped,d.filled].every(count)||
    d.wins>d.trades||d.trades>d.filled||![d.realized,d.baseRealized,d.fees,d.qty].every(Number.isFinite)||
    d.fees<0||d.qty<0||(d.net!==null&&!Number.isFinite(d.net))||
    (d.qty>0?!instrument(d):d.symbol!==null||d.side!==null)) return null;
  return d;
}

function makerSnapshot(m,asof) {
  if(m?.mode!=='paper'||m.version!==1||!count(m.start)||m.start<1||m.start>asof||m.asof!==asof||
    !['Vorlauf','Bereit','Limit aktiv','Offen','Tageslimit','Datenstopp','Warten'].includes(m.state)||
    ![m.window,m.trades,m.wins,m.orders,m.filled,m.partial,m.expired,m.cancelled,m.adverse,m.sampled,m.takerTrades].every(count)||
    m.window>301||m.wins>m.trades||m.trades>m.filled||m.partial>m.filled||m.adverse>m.sampled||m.sampled>m.filled||
    ![m.equity,m.net,m.fees,m.takerNet].every(Number.isFinite)||m.fees<0||Math.abs(m.equity-1000-m.net)>=.01) return null;
  const o=m.order,p=m.position;
  if(o!==null && (!instrument(o)||!positive(o.price)||!positive(o.qty)||!count(o.until)||o.until<asof)) return null;
  if(p!==null && (!instrument(p)||!positive(p.entry)||!positive(p.qty)||!count(p.ts)||p.ts<m.start||p.ts>asof)) return null;
  if((o&&p)||m.orders!==m.filled+m.expired+m.cancelled+(o?1:0)||
    (m.state!=='Datenstopp'&&((m.state==='Limit aktiv')!==!!o||(m.state==='Offen')!==!!p))) return null;
  if(m.depth==null)return m;
  const depth=depthSnapshot(m);
  return {...m,depth,invalidDepth:!depth};
}

function gapSnapshot(g,gaps,asof) {
  if(!g||![g.missed,g.max,g.events24h,g.missed24h].every(count)||
    g.events24h>gaps||g.missed24h>g.missed||g.max>g.missed||g.missed<gaps||
    g.events24h>g.missed24h||(!gaps&&(g.last!==null||g.missed))||
    (gaps&&(!count(g.last)||!g.last||g.last>asof||!g.max))) return null;
  return g;
}

export function scalperSnapshot(data) {
  function check(ok) { if (!ok) throw Error('Ungültiger Scalper-Stand'); }
  check(data?.mode==='paper' && count(data.asof) && data.asof>0 && data.asof<1e11 &&
    count(data.gaps) && Array.isArray(data.bots) && data.bots.length===3);
  const bots=ids.map(id=>{
    const b=data.bots.find(row=>row?.id===id);
    check(b && [b.equity,b.realized,b.open_pnl,b.funding].every(Number.isFinite));
    check([b.fees,b.slippage,b.spread,b.drawdown].every(n=>Number.isFinite(n)&&n>=0));
    check([b.trades,b.valid,b.wins].every(count) && b.wins<=b.trades && b.valid<=b.trades);
    check(typeof b.state==='string' && b.state.length<=40);
    const balance=1000+b.realized, net=b.equity-1000;
    check(Math.abs(b.equity-balance-b.open_pnl)<.01);
    const p=b.position;
    if (p!==null) {
      check(p && ['BTC','ETH','SOL'].includes(p.symbol) && ['long','short'].includes(p.side));
      check([p.qty,p.entry,p.stop,p.target].every(positive) && (p.mark==null||positive(p.mark)));
      check(count(p.ts) && p.ts<=data.asof && p.ts>0);
    } else check(Math.abs(b.open_pnl)<.00001);
    return {...b,balance,net};
  });
  const warmup=bots.some(b=>b.state==='Vorlauf')&&count(data.window)&&data.window<301
    ?301-data.window:null;
  const sentinel=sentinelSnapshot(data.sentinel,data.asof);
  const maker=makerSnapshot(data.maker,data.asof);
  return {maker,invalidMaker:data.maker!=null&&!maker,
    sentinel,invalidSentinel:data.sentinel!=null&&!sentinel,gapStats:gapSnapshot(data.gapStats,data.gaps,data.asof),
    bots,warmup,asof:data.asof,gaps:data.gaps,halted:!!data.error||bots.some(b=>b.state==='Datenstopp'),
    open:bots.filter(b=>b.position).length,net:bots.reduce((sum,b)=>sum+b.net,0)};
}

export function scalperGapLabel(gaps) {
  return gaps+' Datenlücke'+(gaps===1?'':'n')+' insgesamt · alle 3 Scalper';
}

export function scalperHealth(view,failed,now=Date.now()) {
  if (failed) return view?'Abruf fehlgeschlagen · letzter Stand':'Daten nicht verfügbar';
  if (!view) return 'Lädt …';
  if (view.halted) return 'Datenstopp · letzter Stand';
  const age=now/1000-view.asof;
  return age>20 || age< -5?'Stand veraltet · Zeit prüfen':'Aktuell';
}

const css = `
:host{display:block;min-width:0;container-type:inline-size}
*{box-sizing:border-box}
section{--dim:#a1b3ca;--edge:#28394f;--blue:#8dc5ff;--green:#57e4b7;--red:#ff909d;--amber:#ffd084;
color:#edf4ff;font:500 13px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
font-variant-numeric:tabular-nums;background:linear-gradient(154deg,#15253b,#0d1624 52%);
border:1px solid var(--edge);border-radius:20px;padding:14px;overflow-wrap:anywhere}
header,.pair,.row,.title,.meta,.line,.tools,footer{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
header,.pair,.row,.meta,.line,footer{justify-content:space-between}
header{margin-bottom:6px}
h2,h3,p{margin:0}h2{font-size:19px;letter-spacing:-.4px}h3{font-size:14px}
.badge,.code,.side{font-size:11px;font-weight:750;letter-spacing:.5px;color:var(--blue);background:#193758;border-radius:6px;padding:3px 6px}
.tools{margin-left:auto}
.health{font-size:12px;color:var(--green)}
.health:before{content:'';display:inline-block;width:7px;height:7px;border-radius:100%;margin-right:5px;background:currentColor}
.warn,.stale .health{color:var(--amber)}
button,summary{cursor:pointer;color:var(--blue);font:inherit}
button{min-height:44px;min-width:44px;color:#c3d6ed;background:#192a40;border:1px solid #334963;border-radius:10px;font-size:12px;padding:8px 11px}
button:disabled{opacity:.6;cursor:progress}button:focus-visible,summary:focus-visible{outline:2px solid #90c6ff;outline-offset:3px}
.meta,footer,small,.muted,summary{font-size:12px;color:var(--dim)}
.meta{margin-bottom:10px}.meta strong{font-size:14px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
article{align-self:start;min-width:0;background:#111d2d;border:1px solid var(--edge);border-radius:14px;padding:0}
article.active{border-color:#446890;background:linear-gradient(155deg,#192e48,#101d2e 80%)}
.pair{margin:7px 0;align-items:flex-end}.pair span:last-child{text-align:right;margin-left:auto}
.pair b{display:block;font-size:18px;font-weight:680;letter-spacing:-.4px}
.pair span:first-child b{font-size:21px}
.row{margin-top:5px}.line{min-height:22px}
.up{color:var(--green)}.down{color:var(--red)}
.side{background:#0b1522}
summary{display:block;list-style:none;padding:10px 12px;color:inherit;border-radius:14px}
summary::-webkit-details-marker{display:none}
summary .title:after{content:'';margin:0 4px 3px auto;width:7px;height:7px;border:solid var(--blue);border-width:0 2px 2px 0;transform:rotate(45deg)}
details[open] .title:after{transform:rotate(225deg);margin-bottom:-4px}
.breakdown{padding:0 12px 12px}
.breakdown>div{border-top:1px solid var(--edge);margin-top:7px;padding-top:5px}
.breakdown p{font-size:12px;color:var(--dim);margin-top:6px}
footer{padding-top:10px}
.meta{border-top:1px solid var(--edge);padding-top:9px}
.meta b{font-size:16px;color:#edf4ff}
.meta strong{font-size:16px}
.stale article{background:#121c29;border-color:#374251}
.stale .meta,.stale footer{color:var(--amber)}
.gap-details{color:var(--dim);font-size:12px}
.gap-details summary{padding:0;min-height:44px;display:flex;align-items:center;color:var(--blue)}
.gap-details .title{flex:1}
.gap-details p{padding:0 0 8px}
.sentinel{margin-top:10px;border-color:#355171;background:linear-gradient(130deg,#142d41,#101b2c)}
.sentinel summary{font-size:13px}
.sentinel .name{font-size:16px;letter-spacing:-.25px}
.sentinel .title{gap:9px}
.sentinel .state{color:#7fe8cf;font-size:12px}
.sentinel .state.warn,.stale .sentinel .state{color:var(--amber)}
.sentinel .pair{margin:8px 0}
.sentinel .pair b,.sentinel .pair span:first-child b{font-size:17px}
.sentinel .line{font-size:12px}
.sentinel .line small{color:#bed1e8}
.sentinel .journal{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr));gap:5px}
.journal>div{border:1px solid var(--edge);background:#0e1929;border-radius:9px;padding:8px;display:grid;gap:3px}
.sentinel .breakdown{font-size:12px}
.sentinel .breakdown strong{font-size:13px}
.sentinel .latest{display:flex;align-items:baseline;gap:4px 8px;flex-wrap:wrap;margin-top:5px;font-size:12px}
.sentinel .latest b{font-weight:700}
.maker{background:linear-gradient(125deg,#1c294a,#111d30);border-color:#405b8c}
.maker .line{gap:4px 12px}
.maker .v2{margin-top:7px;padding:8px;border-radius:8px;background:#102239;border-left:3px solid var(--blue)}
.maker .depth-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr));gap:4px 20px}
.maker .quote{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;padding:8px;margin:6px 0;background:#0d192a;border-radius:8px}
.maker .quote small{margin-left:auto}
.maker .compare{padding:7px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,115px),1fr));gap:7px}
.maker .compare span{background:#0d192a;border-radius:8px;padding:8px}
.maker .compare b{display:block;font-size:15px}
[hidden]{display:none!important}
@container(max-width:710px){.grid{grid-template-columns:minmax(0,1fr)}}
@container(max-width:440px){
  section{padding:10px}h2{font-size:17px}
  .tools{flex:auto;justify-content:space-between}
  .meta strong,.meta b{font-size:14px}
  summary{padding:9px 10px}
  .pair{margin:4px 0}.pair span:first-child b{font-size:19px}
}
`;

function el(tag,txt='',cls='') {
  const node=document.createElement(tag);
  node.className=cls;
  node.textContent=txt;
  return node;
}

function row(root,label) {
  const line=el('div','','row'),value=el('span');
  line.append(el('small',label),value);
  root.append(line);
  return (txt,cls='')=>{value.textContent=txt;value.className=cls;};
}

function createCard(id,grid) {
  const card=el('article'),title=el('span','','title');
  title.append(el('span',id,'code'),el('b',names[id]));
  const pair=el('span','','pair'),equity=el('b'),net=el('b');
  for(const [label,value] of [['Kontowert',equity],['Netto-PnL',net]]){
    const block=el('span');block.append(el('small',label),value);pair.append(block);
  }
  const top=el('span','','line'),side=el('span'),age=el('small'),floating=el('b');
  top.append(side,age,floating);
  const details=el('details'),trigger=el('summary'),body=el('div','','breakdown');
  trigger.append(title,pair,top);
  const numbers=el('div'),quotes=el('div'),stats=el('div');
  const balance=row(numbers,'Saldo'),closed=row(numbers,'Realisiert'),open=row(numbers,'Offener PnL');
  const qty=row(quotes,'Menge'),entry=row(quotes,'Einstieg'),mark=row(quotes,'Simulierter Ausstieg'),
    stop=row(quotes,'Stopp'),tp=row(quotes,'Ziel');
  quotes.append(el('p','Ausstieg zum Datenstand inklusive Slippage.'));
  const wins=row(stats,'Gewinne / Trades'),valid=row(stats,'Verwertbare Trades'),dd=row(stats,'Max. Rückgang'),
    fees=row(stats,'Gebühren'),spread=row(stats,'Spread'),slip=row(stats,'Slippage'),funding=row(stats,'Funding');
  body.append(quotes,numbers,stats,el('p','Kontowert = Saldo + offener PnL. Kosten sind bereits enthalten.'));
  details.append(trigger,body);card.append(details);grid.append(card);
  return (b,asof)=>{
    equity.textContent=show(b.equity);net.textContent=signed(b.net);net.className=tone(b.net);
    balance(show(b.balance));closed(signed(b.realized),tone(b.realized));open(signed(b.open_pnl),tone(b.open_pnl));
    const p=b.position;
    card.classList.toggle('active',!!p);quotes.hidden=floating.hidden=!p;
    age.className='';
    floating.textContent='Offen '+signed(b.open_pnl);
    floating.className=tone(b.open_pnl);
    if(p){
      const seconds=asof-p.ts;
      side.className='side '+(p.side==='long'?'up':'down');
      side.textContent=p.symbol+(p.side==='long'?' LONG':' SHORT');
      age.textContent=Math.floor(seconds/60)+' min '+seconds%60+' s';
      qty(quantity.format(p.qty)+' '+p.symbol);
      entry(price(p.entry));mark(price(p.mark));stop(price(p.stop));tp(price(p.target));
    }else{
      side.className='muted';side.textContent='Kein Trade offen';
      age.textContent=b.state;age.className=/stopp|limit/i.test(b.state)?'warn':'';
    }
    wins(b.wins+' / '+b.trades);valid(String(b.valid));dd(show(b.drawdown)+' %');
    fees(fine.format(b.fees));spread(fine.format(b.spread));slip(fine.format(b.slippage));funding(fine.format(b.funding));
  };
}

function createDiagnostics(section) {
  const gaps=el('details','','gap-details'),gapTitle=el('summary'),gapLabel=el('span','','title'),gapText=el('p');
  gapTitle.append(gapLabel);gaps.append(gapTitle,gapText);
  const card=el('article','','sentinel'),details=el('details'),summary=el('summary');
  const title=el('span','','title'),state=el('span'),pair=el('span','','pair'),equity=el('b'),net=el('b');
  title.append(el('b','Meridian Sentinel','name'),el('span','PAPER','badge'),state);
  for(const [label,value] of [['Eigenes Konto · USDT',equity],['Netto-PnL',net]]) {
    const block=el('span');block.append(el('small',label),value);pair.append(block);
  }
  const counts=el('span','','line'),latest=el('span','','latest'),position=el('span','','line');
  summary.append(title,pair,counts,position,latest);
  const body=el('div','','breakdown'),stats=el('div'),timeline=el('div','','journal'),history=el('div');
  const session=row(stats,'Seit Neustart'),fills=row(stats,'Gewinne / Trades'),miss=row(stats,'Lücken seit Start');
  history.append(el('strong','Abgelehnte Signale · Simulation'));
  const missed=row(history,'Netto der Abschlüsse'),evaluated=row(history,'Gewinne / Abschlüsse'),
    pending=row(history,'Offen / übersprungen');
  history.append(el('p','Virtuelle Einzeltrades mit je 1.000 USDT Basis können sich zeitlich überschneiden. Die Summe zählt zu keinem Konto.'));
  body.append(stats,el('p','Der regelbasierte Scout sucht Signale. Die separate Risikoprüfung kann jeden Einstieg ablehnen. Die Ausführung erfolgt separat.'),
    timeline,history,el('p','Das Sentinel-Konto startet bei jedem Neustart mit 1.000 USDT und ist vom Gesamt-PnL der drei Scalper getrennt.'));
  details.append(summary,body);card.append(details);
  const unavailable=el('p','','warn');
  section.append(gaps,card,unavailable);
  function decision(node,r) {
    node.append(el('small',stamp.format(r.ts*1000)+' Wien'),el('b',tradeLabel(r)+' · '+r.score+'/100'),
      el('span',r.decision+' · '+r.reason,r.decision==='Veto'?'warn':r.decision==='Freigabe'?'up':'muted'));
  }
  return (view,stale)=>{
    const g=view?.gapStats,s=view?.sentinel;
    gaps.hidden=!g;
    if(g) {
      gapLabel.textContent='24 h · '+g.events24h+(g.events24h===1?' Lücke':' Lücken')+' · '+g.missed24h+' s fehlen';
      gapText.textContent=g.last?'Letzte Lücke bis '+stamp.format(g.last*1000)+' Wien · insgesamt '+g.missed+' s · längste '+g.max+' s.':'Keine Datenlücken erfasst.';
    }
    unavailable.hidden=!view?.invalidSentinel;
    unavailable.textContent=unavailable.hidden?'':'Meridian Sentinel · Kein bestätigter Stand';
    card.hidden=!s;
    latest.replaceChildren();timeline.replaceChildren();
    if(!s)return;
    const halted=stale||s.state==='Datenstopp',sh=s.shadow;
    state.textContent=s.state==='Datenstopp'?'Datenstopp':halted?'Letzter Stand':s.state==='Vorlauf'?'Vorlauf '+s.window+'/301':s.state;
    state.className='state'+(halted||s.state==='Tageslimit'?' warn':'');
    equity.textContent=show(s.equity);net.textContent=signed(s.net);net.className=tone(s.net);
    counts.replaceChildren(el('small','Scout · '+s.signals+' Signale'),el('small',s.rejected+' abgelehnt'),
      el('b',s.vetoes+' Risikovetos',s.vetoes?'warn':'muted'));
    position.hidden=!s.open;
    position.textContent=s.open?tradeLabel(s.open)+' · Einstieg '+price(s.open.entry)+' USDT':'';
    session(stamp.format(s.start*1000)+' Wien');fills(s.wins+' / '+s.trades);miss(String(s.gaps));
    if(halted){
      latest.textContent='Keine aktuelle Entscheidung · '+stamp.format(s.asof*1000)+' Wien';
    }else{
      counts.append(el('small',s.approved+' freigegeben'));
      if(s.recent.length)decision(latest,s.recent[0]);
      else latest.textContent='Noch keine Entscheidung';
      for(const r of s.recent.slice(1)){
        const item=el('div');decision(item,r);timeline.append(item);
      }
    }
    timeline.hidden=!timeline.childElementCount;
    missed(sh.trades?signed(sh.net)+' USDT':'—',sh.trades?tone(sh.net):'');
    evaluated(sh.wins+' / '+sh.trades);pending(sh.open+' / '+sh.skipped);
  };
}

function createMaker(section) {
  const card=el('article','','sentinel maker'),details=el('details'),summary=el('summary');
  const title=el('span','','title'),state=el('span'),pair=el('span','','pair'),equity=el('b'),net=el('b');
  title.append(el('b','Maker Scalper','name'),el('span','PAPER','badge'),state);
  const measure=(root,label,value)=>{
    const block=el('span');block.append(el('small',label),value);root.append(block);
  };
  measure(pair,'Eigenes Konto · USDT',equity);measure(pair,'Netto-PnL',net);
  const quote=el('span','','quote'),counts=el('span','','line');
  const v2=el('span','','line v2'),depthBox=el('div'),metrics=el('div','','depth-grid');
  summary.append(title,pair,quote,counts,v2);
  const closed=row(metrics,'Abgeschlossen · V1 / V2'),results=row(metrics,'V2 · Gewinne / Trades'),
    reduced=row(metrics,'Verkleinert / ausgelassen'),partialExits=row(metrics,'V2 · Teilausstiege'),
    paid=row(metrics,'V2 · Gebuchte Gebühren'),exposure=row(metrics,'V2 · Restposition');
  depthBox.append(el('h3','Maker V2 · Dynamische Größe'),metrics,
    el('p','Je 1.000 USDT pro Testbeginn. V2 nutzt die Limitversuche von V1 und steigt unabhängig aus. Abgeschlossen zählt nur vollständig geschlossene Trades.'));

  const body=el('div','','breakdown'),compare=el('div','','compare'),activity=el('div'),stats=el('div');
  const maker=el('b'),taker=el('b'),delta=el('b');
  measure(compare,'Maker netto',maker);measure(compare,'Taker netto',taker);measure(compare,'Differenz',delta);
  const wins=row(activity,'Maker · Gewinne / Trades'),fees=row(activity,'Gebuchte Gebühren'),
    takerTrades=row(activity,'Taker · Trades'),start=row(activity,'Testbeginn');
  const partial=row(stats,'Davon teilweise ausgeführt'),timeouts=row(stats,'Abgelaufen / storniert'),
    markout=row(stats,'Ungünstiger Mittelkurs nach 10 s');
  body.append(depthBox,compare,el('p','Alle Beträge in USDT. Beide Konten starten pro Neustart mit je 1.000 USDT und zählen separat von S1–S3. Die Differenz ist Maker minus Taker bei denselben Signalen.'),
    activity,stats,el('p','Ausführungen enthalten Teilmengen. Der Kursvergleich zählt nur messbare Fälle.'),
    el('p','Modell mit 10 Sekunden Limitlaufzeit. Einstieg per Post-only-Limit mit 0,02 % Gebühr. Ausstieg und Vergleichskonto per Taker mit 0,05 % je Ausführung.'));
  details.append(summary,body);card.append(details);
  const unavailable=el('p','Maker Scalper · Kein bestätigter Stand','warn');
  section.append(card,unavailable);
  return (view,stale)=>{
    const m=view?.maker;
    unavailable.hidden=!view?.invalidMaker;
    card.hidden=!m;
    quote.replaceChildren();quote.hidden=true;
    if(!m)return;
    const halted=stale||m.state==='Datenstopp';
    const d=m.depth;
    v2.replaceChildren();v2.hidden=!d&&!m.invalidDepth;
    depthBox.hidden=!d;
    if(m.invalidDepth)v2.append(el('span','Maker V2 · Kein bestätigter Stand','warn'));
    if(d){
      const stopped=halted||d.state==='Datenstopp';
      const valid=!stopped&&d.baseMarked&&d.net!==null;
      v2.append(el('b','Maker V2 · '+(halted?'Letzter Stand':d.state),stopped?'warn':''),
        el('span',!stopped&&d.net!==null?'Netto '+signed(d.net)+' USDT':'Netto —'),
        el('b',valid?'V2 − V1 '+signed(d.net-m.net)+' USDT':'Vergleich ausstehend',valid?tone(d.net-m.net):'warn'));
      closed(signed(d.baseRealized)+' / '+signed(d.realized)+' USDT');
      results(d.wins+' / '+d.trades);reduced(d.reduced+' / '+d.skipped);
      partialExits(String(d.partialExits));paid(fine.format(d.fees)+' USDT');
      exposure(stopped?'—':d.qty?quantity.format(d.qty)+' '+tradeLabel(d):'Keine');
    }
    state.textContent=m.state==='Datenstopp'?'Datenstopp':stale?'Letzter Stand':
      m.state==='Vorlauf'?'Vorlauf '+m.window+'/301':m.state;
    state.className='state'+(halted||m.state==='Tageslimit'?' warn':'');
    equity.textContent=show(m.equity);
    for(const [field,value] of [[net,m.net],[maker,m.net],[taker,m.takerNet],[delta,m.net-m.takerNet]]){
      field.textContent=signed(value);field.className=tone(value);
    }
    const p=m.order||m.position;
    if(halted){
      quote.append(el('span','Kein aktueller Orderstand · '+stamp.format(m.asof*1000)+' Wien','warn'));
      quote.hidden=false;
    }else if(p){
      quote.append(el('b',tradeLabel(p),'side '+(p.side==='long'?'up':'down')),
        el('span',quantity.format(p.qty)+' '+p.symbol+' · '+(m.order?'Limit '+price(p.price):'Einstieg '+price(p.entry))+' USDT'),
        el('small',(m.order?'Bis '+stamp.format(p.until*1000):'Seit '+stamp.format(p.ts*1000))+' Wien'));
      quote.hidden=false;
    }
    counts.replaceChildren(el('small',m.filled+' von '+m.orders+' Limits ausgeführt'),
      el('small','Taker-PnL '+signed(m.takerNet)),el('b','Differenz '+signed(m.net-m.takerNet),tone(m.net-m.takerNet)));
    start(stamp.format(m.start*1000)+' Wien');wins(m.wins+' / '+m.trades);fees(fine.format(m.fees));
    takerTrades(String(m.takerTrades));partial(String(m.partial));timeouts(m.expired+' / '+m.cancelled);
    markout(m.sampled?m.adverse+' von '+m.sampled:'—');
  };
}

const mounted=new WeakMap();
export function mountScalpers(container,readStatus) {
  if(mounted.has(container)) return mounted.get(container);
  const host=el('div'),root=host.attachShadow({mode:'open'}),section=el('section');
  section.setAttribute('aria-label','AI Scalper · Paperkonten');
  const head=el('header'),title=el('div','','title'),tools=el('div','','tools'),health=el('span','','health');
  health.setAttribute('role','status');
  const button=el('button');button.type='button';
  button.setAttribute('aria-label','Aktualisieren');button.title='Aktualisieren';
  const ns='http://www.w3.org/2000/svg',icon=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
  icon.setAttribute('viewBox','0 0 24 24');icon.setAttribute('width','19');icon.setAttribute('height','19');
  icon.setAttribute('aria-hidden','true');icon.style.display='block';
  path.setAttribute('fill','none');path.setAttribute('stroke','currentColor');path.setAttribute('stroke-width','2');
  path.setAttribute('d','M20 5v6h-6 M20 11a8 8 0 1 0-1 5');icon.append(path);button.append(icon);
  title.append(el('h2','AI Scalper'),el('span','PAPER','badge'));
  tools.append(health,button);head.append(title,tools);
  const meta=el('div','','meta'),summary=el('b'),total=el('strong'),when=el('span'),gapsInfo=el('span'),progress=el('span');
  meta.append(summary,total);
  const grid=el('div','','grid'),footer=el('footer'),cards=ids.map(id=>createCard(id,grid));
  footer.append(when,gapsInfo,progress);section.append(head,meta,grid,footer);root.append(el('style',css),section);container.append(host);
  const diagnostics=createDiagnostics(section),drawMaker=createMaker(section);
  let view=null,failed=false,busy=false,disposed=false,visible=false;
  function paint() {
    const label=scalperHealth(view,failed),stale=label!=='Aktuell';
    section.classList.toggle('stale',stale);
    if(health.textContent!==label) health.textContent=label;
    grid.hidden=footer.hidden=meta.hidden=!view;
    diagnostics(view,stale);drawMaker(view,stale);
    if(!view)return;
    const {open,net,asof,gaps}=view;
    when.textContent=stamp.format(asof*1000)+' Wien';
    gapsInfo.textContent=scalperGapLabel(gaps);
    gapsInfo.className=gaps?'warn':'';
    progress.hidden=!view.warmup;
    progress.textContent=view.warmup?'Vorlauf · noch '+view.warmup+' Messpunkte':'';
    summary.textContent=show(view.bots.reduce((sum,b)=>sum+b.equity,0))+' USDT · '+open+' offen';
    total.textContent='Gesamt-PnL '+signed(net);total.className=tone(net);
    cards.forEach((draw,i)=>draw(view.bots[i],asof));
  }
  async function refresh(){
    if(disposed||document.hidden||!visible||!host.isConnected)return;
    paint();
    if(busy)return;
    busy=button.disabled=true;
    try{
      const current=scalperSnapshot(await readStatus());
      if(view && current.asof<view.asof) throw Error('Ältere Messung');
      view=current;failed=false;
    }catch{failed=true;}
    finally{busy=button.disabled=false;if(!disposed)paint();}
  }
  const observer=typeof IntersectionObserver==='function'?new IntersectionObserver(entries=>{
    visible=entries[entries.length-1].isIntersecting;
    if(visible)void refresh();
  }):null;
  paint();
  if(observer)observer.observe(host);else{visible=true;void refresh();}
  document.addEventListener('visibilitychange',refresh);button.addEventListener('click',refresh);
  const timer=setInterval(()=>{if(!host.isConnected)destroy();else void refresh();},5000);
  function destroy(){
    disposed=true;observer?.disconnect();clearInterval(timer);
    document.removeEventListener('visibilitychange',refresh);
    host.remove();mounted.delete(container);
  }
  mounted.set(container,destroy);
  return destroy;
}

export function connectScalpers(doc,access){
  const bots=doc.getElementById('view-bots'),command=doc.getElementById('view-command');
  if(!bots||!command)return;
  const panel=doc.createElement('div');
  panel.id='ai-scalper-panel';
  panel.className='scalper-accounts';
  panel.style.display='block'; // Also visible in the compact accounts-only layout.
  panel.style.minWidth='0';
  panel.style.marginBlock='8px';
  panel.style.order='0';
  let destroy,controller;
  function place(){
    const anchor=doc.getElementById(!bots.hidden?'bots-heading':'command-portfolio');
    if(anchor&&anchor.nextElementSibling!==panel)anchor.after(panel);
  }
  const observer=new MutationObserver(place);
  function clear(){
    observer.disconnect();
    controller?.abort();
    destroy?.();
    destroy=null;
    panel.remove();
  }
  async function read(){
    const token=access.getToken();
    if(!token)throw Error('locked');
    const active=controller=new AbortController();
    const timer=setTimeout(()=>active.abort(),6000);
    try{
      const response=await fetch('https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/scalpers',{
        method:'GET',cache:'no-store',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',
        headers:{authorization:'Bearer '+token,accept:'application/json'},signal:active.signal
      });
      if(active.signal.aborted||access.getToken()!==token)throw Error('locked');
      if(response.status===401||response.status===403)access.lock();
      if(!response.ok)throw Error('offline');
      return await response.json();
    }finally{clearTimeout(timer);}
  }
  access.registerReader(clear);
  access.subscribe(({status})=>{
    if(status!=='unlocked')return clear();
    if(destroy)return;
    place();
    observer.observe(bots,{attributes:true,attributeFilter:['hidden']});
    destroy=mountScalpers(panel,read);
  });
}

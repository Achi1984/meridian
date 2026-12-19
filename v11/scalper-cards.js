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
  return {bots,asof:data.asof,gaps:data.gaps,halted:!!data.error||bots.some(b=>b.state==='Datenstopp'),
    open:bots.filter(b=>b.position).length,net:bots.reduce((sum,b)=>sum+b.net,0)};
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
header,.pair,.row,.title,.meta,.line,.tools{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
header,.pair,.row,.meta,.line{justify-content:space-between}
header{margin-bottom:10px}
h2,h3,p{margin:0}h2{font-size:19px;letter-spacing:-.4px}h3{font-size:14px}
.badge,.code,.side{font-size:11px;font-weight:750;letter-spacing:.5px;color:var(--blue);background:#193758;border-radius:6px;padding:3px 6px}
.tools{margin-left:auto}
.health{font-size:12px;color:var(--green)}
.health:before{content:'';display:inline-block;width:7px;height:7px;border-radius:100%;margin-right:5px;background:currentColor}
.warn,.stale .health{color:var(--amber)}
button,summary{cursor:pointer;color:var(--blue);font:inherit}
button{color:#c3d6ed;background:#192a40;border:1px solid #334963;border-radius:10px;font-size:12px;padding:8px 11px}
button:disabled{opacity:.6;cursor:progress}button:focus-visible,summary:focus-visible{outline:2px solid #90c6ff;outline-offset:3px}
.meta,footer,small,.muted,summary{font-size:12px;color:var(--dim)}
.meta{margin-bottom:10px}.meta strong{font-size:14px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
article{min-width:0;background:#111d2d;border:1px solid var(--edge);border-radius:14px;padding:11px}
article.active{border-color:#446890;background:linear-gradient(155deg,#192e48,#101d2e 80%)}
.pair{margin:12px 0;align-items:flex-end}.pair div:last-child{text-align:right;margin-left:auto}
.pair b{display:block;font-size:17px;font-weight:680;letter-spacing:-.4px}
.pair div:first-child b{font-size:21px}
.row{margin-top:4px}.line{margin-bottom:6px}
.up{color:var(--green)}.down{color:var(--red)}
.side{background:#0b1522}
.position{margin-top:10px;padding-top:10px;border-top:1px solid var(--edge)}
summary{color:var(--blue);padding:11px 0 2px}
details[open] summary{margin-bottom:6px}
footer{padding-top:10px}
.stale article{background:#121c29;border-color:#374251}
.stale .meta{color:var(--amber)}
[hidden]{display:none!important}
@container(max-width:680px){
  .grid{grid-template-columns:minmax(0,1fr)}article{padding:12px}
  .pair{margin:8px 0}.pair b{font-size:20px}.pair div:first-child b{font-size:23px}
  .numbers,.quotes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2px 16px}
  .numbers .row:first-child,.quotes .row:first-child{grid-column:1/-1}
  .numbers .row,.quotes .row{flex-wrap:wrap}
}
@container(max-width:383px){
  section{padding:10px}.numbers,.quotes{display:block}
  h2{font-size:17px}.tools{margin-left:0;width:100%;justify-content:space-between}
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
  const card=el('article'),title=el('div','','title');
  title.append(el('span',id,'code'),el('h3',names[id]));
  const pair=el('div','','pair'), equity=el('b'), net=el('b');
  for(const [label,value] of [['Kontowert',equity],['Netto-PnL',net]]){
    const block=el('div');block.append(el('small',label),value);pair.append(block);
  }
  const numbers=el('div','','numbers');
  const balance=row(numbers,'Saldo'),closed=row(numbers,'Realisiert'),open=row(numbers,'Offen');
  const pos=el('div','','position'),top=el('div','','line'),side=el('span'),age=el('small');
  top.append(side,age);
  const quotes=el('div','','quotes'),qty=row(quotes,'Menge'),entry=row(quotes,'Einstieg'),
    mark=row(quotes,'Ausstieg¹'),stop=row(quotes,'Stopp'),tp=row(quotes,'Ziel');
  pos.append(top,quotes);
  const details=el('details');
  details.append(el('summary','Bilanz & Kosten'));
  const wins=row(details,'Gewinne / Trades'),valid=row(details,'Verwertbare Trades'),dd=row(details,'Max. Rückgang'),
    fees=row(details,'Gebühren'),spread=row(details,'Spread'),slip=row(details,'Slippage'),funding=row(details,'Funding');
  card.append(title,pair,numbers,pos,details);grid.append(card);
  return (b,asof)=>{
    equity.textContent=show(b.equity);net.textContent=signed(b.net);net.className=tone(b.net);
    balance(show(b.balance));closed(signed(b.realized),tone(b.realized));open(signed(b.open_pnl),tone(b.open_pnl));
    const p=b.position;
    card.classList.toggle('active',!!p);quotes.hidden=!p;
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
    wins(b.wins+' / '+b.trades);valid(b.valid+' / 500');dd(show(b.drawdown)+' %');
    fees(fine.format(b.fees));spread(fine.format(b.spread));slip(fine.format(b.slippage));funding(fine.format(b.funding));
  };
}

const mounted=new WeakMap();
export function mountScalpers(container,readStatus) {
  if(mounted.has(container)) return mounted.get(container);
  const host=el('div'),root=host.attachShadow({mode:'open'}),section=el('section');
  section.setAttribute('aria-label','AI Scalper · Paperkonten');
  const head=el('header'),title=el('div','','title'),tools=el('div','','tools'),health=el('span','','health');
  health.setAttribute('role','status');
  const button=el('button','Aktualisieren');button.type='button';
  title.append(el('h2','AI Scalper'),el('span','PAPER','badge'));
  tools.append(health,button);head.append(title,tools);
  const meta=el('div','','meta'),summary=el('span'),total=el('strong'),when=el('span');
  meta.append(summary,total,when);
  const grid=el('div','','grid'),footer=el('footer'),cards=ids.map(id=>createCard(id,grid));
  section.append(head,meta,grid,footer);root.append(el('style',css),section);container.append(host);
  let view=null,failed=false,busy=false,disposed=false,visible=false;
  function paint() {
    const label=scalperHealth(view,failed),stale=label!=='Aktuell';
    section.classList.toggle('stale',stale);
    if(health.textContent!==label) health.textContent=label;
    grid.hidden=footer.hidden=meta.hidden=!view;
    if(!view)return;
    const {open,net,asof,gaps}=view;
    when.textContent=stamp.format(asof*1000)+' Wien';
    summary.textContent=show(view.bots.reduce((sum,b)=>sum+b.equity,0))+' USDT · '+open+' offen';
    total.textContent='Gesamt-PnL '+signed(net);total.className=tone(net);
    cards.forEach((draw,i)=>draw(view.bots[i],asof));
    footer.textContent=(open?'¹ Simulierter Ausstiegskurs inkl. Slippage zum Datenstand. ':'')+
      'Kontowert = Saldo + offener PnL. Kosten bereits enthalten. '+gaps+' Datenlücke'+(gaps===1?'':'n')+'.';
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
  panel.style.marginBlock='12px';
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

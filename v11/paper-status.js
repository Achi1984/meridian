import {hybridStatus} from './btc-hybrid-paper-status.js';

const api = 'https://api.github.com/repos/Achi1984/meridian';
const raw = name => api + '/contents/' + name + '?ref=paper-dashboard-data';
const uncertain = ['unknown', 'Unbekannt', 'Laufdaten fehlen'];

export function okxStatus(report, now = Date.now()) {
  const obs = report?.observation;
  const stamp = obs?.decisionTs;
  if (report?.instrument !== 'BTC-USD_UM_XPERP-310328' || !Number.isSafeInteger(stamp) ||
      !['LONG','SHORT','FLAT'].includes(obs.flatStartSignal) || stamp > now || !report.sessions) return uncertain;
  if (now-stamp > 90*60000) return ['warn', 'Stand veraltet', 'Letzte Signalprüfung', stamp];
  const open = Object.values(report.sessions).find(t => t.state !== 'closed');
  if (open) {
    if (open.state === 'reserved' || open.state === 'exit_due') return ['warn', 'Im Abgleich', 'Orderbestätigung ausstehend', stamp];
    if (open.state !== 'tracking') return uncertain;
    return ['on','Aktiv',open.demoFilled ? 'Demoposition offen' : 'Papiervergleich läuft', stamp];
  }
  if (now >= Date.UTC(2026,11,8)) return ['off','Beendet','Einstiegsfenster geschlossen',stamp];
  const today = Object.hasOwn(report.sessions, obs.lastSessionUtc);
  const detail = today ? 'Tagessignal verarbeitet' : obs.flatStartSignal === 'FLAT' ? 'Wartet auf Signal' :
    obs.status !== 'EVALUATED' ? 'Wartet auf Stundenvergleich' : 'Signal ' + obs.flatStartSignal;
  return ['on','Aktiv',detail,stamp];
}

export function runStatus(run) {
  const stamp = Date.parse(run?.updated_at);
  if (!Number.isFinite(stamp)) return uncertain;
  if (run.status === 'in_progress') return ['on','Aktiv','Paperlauf läuft',stamp];
  if (['queued','waiting','pending','requested'].includes(run.status)) return ['warn','Wartet','Lauf eingeplant',stamp];
  if (run.status !== 'completed') return uncertain;
  if (run.conclusion === 'success') return ['off','Beendet','Lauf abgeschlossen',stamp];
  if (run.conclusion === 'cancelled') return ['off','Gestoppt','Lauf abgebrochen',stamp];
  return ['off','Gestoppt','Laufergebnis: ' + (run.conclusion || 'unbekannt'),stamp];
}

async function read(url, isRaw=false) {
  const response = await fetch(url,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(12000),
    headers:{Accept:isRaw?'application/vnd.github.raw+json':'application/vnd.github+json'}});
  if (!response.ok) throw Error('unavailable');
  return response.json();
}
function reportStatus(stamp, interval, state, now = Date.now()){
  if(!Number.isSafeInteger(stamp)||stamp<=0||stamp>now+60000)return uncertain;
  if(state[0]!=='off' && now-stamp>interval*60000)return ['warn','Stand veraltet','Letzter Bericht',stamp];
  return [...state,stamp];
}
const breadthCoins = ['ETH','SOL','XRP','DOGE','ADA','AVAX','LINK'];
const marketNumber = new Intl.NumberFormat('de-AT', { maximumFractionDigits: 2 });

function waitingDetail(panel) {
  const btc = panel?.BTC;
  if (!Number.isFinite(btc?.changePct) || !Number.isFinite(btc?.volumeMultiple)) return 'Signal neutral';
  const short = btc.changePct < 0;
  const flag = short ? 'selling' : 'buying';
  if (!breadthCoins.every(coin => typeof panel[coin]?.[flag] === 'boolean')) return 'Signal neutral';
  const confirmations = breadthCoins.filter(coin => panel[coin][flag]).length;
  return 'BTC 1h ' + marketNumber.format(btc.changePct) + ' % (ab ' + (short ? '−' : '+') + '1,5 %)' +
    ' · Volumen ' + marketNumber.format(btc.volumeMultiple) + '× (ab 1,5×)' +
    ' · ' + (short ? 'Short' : 'Long') + ' ' + confirmations + '/7 Altcoins (ab 4)';
}

export function daytraderStatus(trend, now = Date.now()) {
  const bot = trend?.daytrader;
  const signal = bot?.signal;
  if (!['long','short','neutral','unknown'].includes(signal)) return uncertain;
  const status = (tone, label, detail) => reportStatus(trend.closedAt, 45, [tone,label,detail], now);
  if (bot.position) {
    if (!['long','short'].includes(bot.position.side)) return uncertain;
    const position = bot.position.side === 'long' ? 'Longposition offen' : 'Shortposition offen';
    if (bot.quoteStatus === 'unavailable') return status('warn','Kurs fehlt',position + ' · Ausstiegsprüfung ausstehend');
    if (signal === 'unknown') return status('warn','Marktdaten fehlen',position);
    return status('on','Aktiv',position);
  }
  if (signal === 'unknown') return status('warn','Prüfen','Marktdaten unvollständig');
  if (signal === 'neutral') return status('on','Wartet auf Signal',waitingDetail(trend.panel));
  const direction = signal === 'short' ? 'Short' : 'Long';
  if (bot.entered) return status('on','Aktiv',direction + '-Signal bereits gehandelt');
  if (bot.quoteStatus === 'unavailable') return status('warn','Kurs fehlt',direction + '-Signal · Einstiegskurs fehlt');
  return status('on','Aktiv',direction + '-Signal');
}

const sources = [
  ['BTC-Hybrid · Short-Ausnahme',async()=>{
    try {return hybridStatus(await read(raw('btc-hybrid-short-exception.json'),true));}
    catch {return hybridStatus(null);}
  }],
  ['BTC Volumen-Daytrader',async()=>daytraderStatus((await read(raw('short-radar.json'),true)).marketTrend)],
  ['BTC Short-Compounder',async()=>{
    const r=await read(raw('btc-compound-paper.json'),true);
    if(!r.bots?.Short?.compound||!r.bots.Short.fixed)return uncertain;
    const phase={running:['on','Aktiv',r.bots.Short.position?'Shortposition offen':'Wartet auf Einstieg'],
      planned:['warn','Geplant','Start ausstehend'],final:['off','Beendet','Paperlauf abgeschlossen']}[r.phase];
    return phase?reportStatus(typeof r.asOf==='number'?r.asOf:Date.parse(r.asOf),90,phase):uncertain;
  }],
  ['OKX Fib 15 min · Demo und Paper',async()=>{
    const r=await read(raw('fib-demo.json'),true);
    const frame=r.frames?.['15m'];
    const signal={wait:'Wartet auf Signal',buy:'Long-Signal',sell:'Short-Signal'}[frame?.signal];
    if(!signal||!Number.isSafeInteger(frame.bar))return uncertain;
    return reportStatus(frame.bar+900000,45,['on','Aktiv',signal]);
  }]
];

export function mountPaperStatus(panel) {
  const rows=panel.querySelector('[data-status-rows]');
  const count=panel.querySelector('output');
  const button=panel.querySelector('button');
  const view=panel.closest('.view');
  let last=0;
  async function refresh(force=false) {
    if (view.hidden || document.hidden || button.disabled || (!force && Date.now()-last<600000)) return;
    button.disabled=true;
    try {
      const results=await Promise.all(sources.map(async ([name,load])=>{
        try {return [name,await load()];} catch {return [name,uncertain];}
      }));
      const visible = results;
      const order={on:0,warn:1,unknown:2,off:3};
      visible.sort((a,b)=>order[a[1][0]]-order[b[1][0]]);
      const fragment=document.createDocumentFragment();
      const expanded = new Set(Array.from(rows.querySelectorAll('details[open]'), item => item.dataset.strategy));
      for (const [name,[tone,label,detail,stamp,lines]] of visible) {
        const row=document.createElement('div');
        const title=document.createElement('strong');
        title.textContent=name;
        const badge=document.createElement('span');
        badge.dataset.tone=tone;
        badge.textContent=label;
        const note=document.createElement('small');
        note.textContent=detail+(stamp?' · '+new Date(stamp).toLocaleString('de-AT',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Vienna'})+' Wien':'');
        row.append(title,badge,note);
        if (lines) {
          const disclosure=document.createElement('details');
          disclosure.dataset.strategy=name;
          disclosure.open=expanded.has(name);
          const summary=document.createElement('summary');
          summary.textContent='Vergleichsdetails';
          disclosure.append(summary);
          for (const line of lines) {
            const item=document.createElement('p');
            item.textContent=line;
            disclosure.append(item);
          }
          row.append(disclosure);
        }
        fragment.append(row);
      }
      rows.replaceChildren(fragment);
      count.replaceChildren();
      const groups = [['on','aktiv'],['warn','prüfen'],['off','beendet'],['unknown','unklar']];
      for (const [tone,label] of groups) {
        const total = visible.filter(([,status])=>status[0]===tone).length;
        if (!total && tone!=='on') continue;
        const item = document.createElement('span');
        item.dataset.tone = tone;
        item.textContent = total+' '+label;
        count.append(item);
      }
      last=Date.now();
    } finally {button.disabled=false;}
  }
  panel.addEventListener('toggle',()=>refresh());
  button.addEventListener('click',()=>refresh(true));
  new MutationObserver(()=>refresh()).observe(view,{attributes:true,attributeFilter:['hidden','class']});
  document.addEventListener('visibilitychange',()=>refresh());
  setInterval(()=>refresh(),60000);
  refresh();
}

if (typeof document !== 'undefined') {
  const card=document.getElementById('bot-read-root')?.closest('section.card');
  if (card && !document.getElementById('paper-status-panel')) {
    const panel=document.createElement('details');
    panel.className='card';
    panel.id='paper-status-panel';
    panel.innerHTML='<summary>Fokusstrategien · Laufstatus <output aria-live="polite">Status wird geladen …</output></summary><div data-status-rows></div><button type="button">Status aktualisieren</button>';
    card.before(panel);
    mountPaperStatus(panel);
  }
}

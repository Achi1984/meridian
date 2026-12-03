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
function reportStatus(stamp, interval, state){
  if(!Number.isSafeInteger(stamp)||stamp<=0||stamp>Date.now()+60000)return uncertain;
  if(state[0]!=='off' && Date.now()-stamp>interval*60000)return ['warn','Stand veraltet','Letzter Bericht',stamp];
  return [...state,stamp];
}
const sources = [
  ['BTC Volumen-Daytrader',async()=>{
    const trend=(await read(raw('short-radar.json'),true)).marketTrend;
    const signals={long:'Signal Long',short:'Signal Short',neutral:'Wartet auf Signal',unknown:'Marktdaten unvollständig'};
    const signal=trend?.daytrader?.signal;
    if(!Object.hasOwn(signals,signal))return uncertain;
    return reportStatus(trend.closedAt,45,signal==='unknown'?['warn','Prüfen',signals[signal]]:
      ['on','Aktiv',signals[signal]]);
  }],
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
      for (const [name,[tone,label,detail,stamp]] of visible) {
        const row=document.createElement('div');
        const title=document.createElement('strong');
        title.textContent=name;
        const badge=document.createElement('span');
        badge.dataset.tone=tone;
        badge.textContent=label;
        const note=document.createElement('small');
        note.textContent=detail+(stamp?' · '+new Date(stamp).toLocaleString('de-AT',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Vienna'})+' Wien':'');
        row.append(title,badge,note);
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

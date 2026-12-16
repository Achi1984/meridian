// "Heute · Demo-Strategien": one compact card at the top of Strategien.
// Reads only public paper-dashboard-data files; shows watchdog alarms first. No orders, no private data.
import {read, raw, watchdogStatus, okxDemoD2Status, forwardTrackerStatus, cubrikDemoStatus, mtForwardStatus} from './paper-status.js?v=B20-M11-FIX11';

const FILES = [
  ['Wächter', 'watchdog-status.json', watchdogStatus],
  ['OKX-Demo D2', 'okx-demo-d2.json', okxDemoD2Status],
  ['cubrik', 'cubrik-demo-ledger.json', cubrikDemoStatus],
  ['Forward D2/D3', 'meridian-forward.json', forwardTrackerStatus],
  ['MT', 'meridian-forward-mt.json', mtForwardStatus],
];

// Pure: turns status tuples into the card model. results: [[label, [tone, badge, head, stamp, lines]]]
export function todayModel(results) {
  const rows = results.map(([label, s]) => ({label, tone: s[0], badge: s[1], text: s[2]}));
  const watchdog = results.find(([label]) => label === 'Wächter')?.[1];
  const alarms = watchdog && watchdog[0] === 'warn' && watchdog[1] === 'Alarm' ? (watchdog[4] || []).slice(0, 3) : [];
  const problems = rows.filter(r => r.tone === 'warn').length;
  const tone = alarms.length || problems ? 'warn' : rows.every(r => r.tone === 'on') ? 'on' : 'unknown';
  const headline = alarms.length ? 'Wächter meldet Alarm' : problems ? problems + ' Punkt(e) prüfen' :
    tone === 'on' ? 'Alles planmäßig' : 'Teilweise ohne Daten';
  return {tone, headline, alarms, rows};
}

function render(card, model) {
  card.dataset.tone = model.tone;
  const head = card.querySelector('[data-today-head]');
  head.textContent = model.headline;
  const list = card.querySelector('[data-today-rows]');
  list.replaceChildren();
  for (const text of model.alarms) {
    const p = document.createElement('p');
    p.className = 'today-alarm';
    p.textContent = '⚠ ' + text;
    list.append(p);
  }
  for (const r of model.rows) {
    const p = document.createElement('p');
    const b = document.createElement('strong');
    b.textContent = r.label + ': ';
    const t = document.createElement('span');
    t.dataset.tone = r.tone;
    t.textContent = r.badge + (r.text ? ' · ' + r.text : '');
    p.append(b, t);
    list.append(p);
  }
}

function mount(viewId, anchor, id, caption) {
  const view = document.getElementById(viewId);
  if (!view || !anchor || document.getElementById(id)) return;
  const card = document.createElement('section');
  card.className = 'card meridian-today';
  card.id = id;
  card.setAttribute('aria-label', 'Heute');
  card.innerHTML = '<div class="card-head"><span class="card-kicker">HEUTE · DEMO-STRATEGIEN</span>' +
    '<span class="state-label" data-today-head>Wird geladen …</span></div><div data-today-rows></div>' +
    '<p class="caption">' + caption + '</p>';
  anchor.before(card);
  let last = 0;
  const refresh = async () => {
    if (view.hidden || document.hidden || Date.now() - last < 300000) return;
    last = Date.now();
    const results = await Promise.all(FILES.map(async ([label, file, fn]) => {
      try {return [label, fn(await read(raw(file), true))];} catch {return [label, fn(null)];}
    }));
    render(card, todayModel(results));
  };
  new MutationObserver(() => refresh()).observe(view, {attributes: true, attributeFilter: ['hidden', 'class']});
  document.addEventListener('visibilitychange', () => refresh());
  setInterval(() => refresh(), 60000);
  refresh();
}

if (typeof document !== 'undefined') {
  // Styles live here, not in index.html: test fixtures pin index.html line numbers.
  const style = document.createElement('style');
  style.textContent = '#paper-status-panel>summary output span{transform:none}' +
    '.meridian-today[data-tone=warn]{border-color:var(--reading-alert,#ffcc85)}' +
    '.meridian-today [data-today-head]{font-weight:600}' +
    '.meridian-today[data-tone=warn] [data-today-head],.meridian-today .today-alarm{color:var(--reading-alert,#ffcc85)}' +
    '.meridian-today[data-tone=on] [data-today-head]{color:var(--reading-positive,#83ddb3)}' +
    '.meridian-today [data-today-rows] p{margin:.35rem 0;font-size:.9rem;line-height:1.35}' +
    '.meridian-today span[data-tone=warn]{color:var(--reading-alert,#ffcc85)}';
  document.head.append(style);
  // Command bleibt vorerst ohne diese Karte: der Browser-Sicherheitstest erlaubt dort nur die zentrale
  // Zugriffsprüfung und den öffentlichen Paper-Checkpoint als Abrufe (test/v11-agent-status-chrome.test.js).
  // Strategien: aktive Demo-Strategien zuerst, vor den älteren Paper-Bots.
  mount('view-strategies', document.getElementById('strategy-load-status'), 'meridian-today-strategies',
    'Aktive Demo-Strategien · ältere Paper-Bots folgen darunter, veraltete Meldungen im Strategiearchiv');
}

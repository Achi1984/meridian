// "Heute · Demo-Strategien": compact card on Command and at the top of Strategien.
// Reads only public paper-dashboard-data files; shows watchdog alarms first. No orders, no private data.
import {read, raw, watchdogStatus, okxDemoD2Status, forwardTrackerStatus, cubrikDemoStatus, mtForwardStatus, mtExecutionStatus, listingForwardStatus} from './paper-status.js?v=B20-M11-FIX11';

const FILES = [
  ['Wächter', 'watchdog-status.json', watchdogStatus],
  ['OKX-Demo D2', 'okx-demo-d2.json', okxDemoD2Status],
  ['cubrik', 'cubrik-demo-ledger.json', cubrikDemoStatus],
  ['Forward D2/D3', 'meridian-forward.json', forwardTrackerStatus],
  ['MT', 'meridian-forward-mt.json', mtForwardStatus],
  ['MT-Demo', 'watchdog-status.json', mtExecutionStatus],
  ['Listing-Short', 'meridian-forward-listing.json', listingForwardStatus],
];

// Rows that carry no information yet are left out of the card.
const isQuiet = r => (r.label === 'Forward D2/D3' && r.tone === 'on' && /: 0 abgeschl\. Trades/.test(r.text) && !/offen/.test(r.text)) ||
  (r.label === 'MT-Demo' && r.tone === 'unknown') || (r.label === 'Listing-Short' && r.tone === 'unknown');

// Signed money and percent figures get colour: green for gains, red for losses.
const SIGNED = /([+−–-]\s?\d[\d\u00a0\u202f .,]*\s?(?:USDC|USD|%))/;
export function colourSegments(text) {
  return String(text).split(SIGNED).filter(Boolean).map(part =>
    SIGNED.test(part) && new RegExp('^' + SIGNED.source + '$').test(part) ?
      {text: part, tone: part.trim().startsWith('+') ? 'pos' : 'neg'} : {text: part});
}
function appendColoured(el, text) {
  for (const seg of colourSegments(text)) {
    if (!seg.tone) { el.append(seg.text); continue; }
    const n = document.createElement('b');
    n.className = 'today-num-' + seg.tone;
    n.textContent = seg.text;
    el.append(n);
  }
}

// Pure: one short clause per detail line (first sentence/clause, at most 90 characters).
export function briefLine(line) {
  let t = String(line).replace(/\s+/g, ' ').trim();
  const cut = t.slice(20).search(/;\s|\.\s(?=[A-ZÄÖÜ])|\s\(/);
  if (cut >= 0) t = t.slice(0, cut + 20).replace(/;$/, '');
  return t.length > 90 ? t.slice(0, 89).replace(/\s+\S*$/, '') + ' …' : t;
}
const MAX_LINES = 2;
const stampText = ms => typeof ms === 'number' && ms > 1e12 ?
  'Stand ' + new Date(ms).toLocaleString('de-AT', {timeZone:'Europe/Vienna', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) + ' Wien' : '';

// Pure: turns status tuples into the card model. results: [[label, [tone, badge, head, stamp, lines]]]
export function todayModel(results) {
  const rows = results.map(([label, s]) => {
    const lines = s[4] || [];
    // Show flagged markets before routine comparison rows in the two-line preview.
    const all = label === 'MT-Demo' ? [...lines].sort((a,b) =>
      Number(b.includes('⚠')) - Number(a.includes('⚠'))) : lines;
    return {label, tone: s[0], badge: s[1], text: s[2], stamp: stampText(s[3]),
      lines: all.slice(0, MAX_LINES).map(briefLine), hidden: Math.max(0, all.length - MAX_LINES)};
  })
    .filter(r => !isQuiet(r))
    .sort((a,b) => Number(['off','warn'].includes(b.tone)) - Number(['off','warn'].includes(a.tone)));
  const watchdog = results.find(([label]) => label === 'Wächter')?.[1];
  const alarms = watchdog && watchdog[0] === 'warn' && watchdog[1] === 'Alarm' ? (watchdog[4] || []).slice(0, 3) : [];
  const problems = rows.filter(r => r.tone === 'warn').length;
  const stopped = rows.filter(r => r.tone === 'off').length;
  const missing = results.filter(([,status]) => status[0] === 'unknown').map(([label]) => label);
  const empty = missing.length === results.length;
  const tone = alarms.length || problems ? 'warn' : stopped ? 'off' :
    empty || missing.length || !rows.length ? 'unknown' : 'on';
  const headline = alarms.length ? 'Wächter meldet Alarm' : problems ?
    (problems === 1 ? '1 Hinweis' : problems + ' Hinweise') :
    stopped ? stopped + ' inaktiv' : empty ? 'Keine Laufdaten verfügbar' :
    tone === 'on' ? 'Alles planmäßig' : 'Teilweise ohne Daten';
  return {tone, headline, alarms, rows, missing, empty};

}

function render(card, model) {
  card.dataset.tone = model.tone;
  const head = card.querySelector('[data-today-head]');
  head.textContent = model.headline;
  const list = card.querySelector('[data-today-rows]');
  const expanded = new Set([...list.querySelectorAll('[aria-expanded="true"]')].map(b=>b.dataset.label));
  const focused = list.contains(document.activeElement) ? document.activeElement.dataset.label : null;
  list.replaceChildren();
  for (const text of model.alarms) {
    const p = document.createElement('p');
    p.className = 'today-alarm';
    p.textContent = '⚠ ' + text;
    list.append(p);
  }
  if (model.missing.length) {
    const note = document.createElement('p');
    note.className = 'today-missing';
    note.textContent = 'Ohne Daten · ' + model.missing.join(' · ');
    list.append(note);
  }
  for (const r of model.rows) {
    if (r.tone === 'unknown' && !r.lines.length && !r.stamp) continue;
    // One compact line per strategy (dot · name · key fact); details fold out on tap.
    // div + button, not <details>: other Strategien modules react to details elements in the view.
    const row = document.createElement('div');
    row.className = 'today-row';
    row.dataset.tone = r.tone;
    const sum = document.createElement('button');
    sum.type = 'button';
    sum.className = 'today-sum';
    sum.dataset.label = r.label;
    const dot = document.createElement('i');
    dot.dataset.tone = r.tone;
    dot.setAttribute('aria-label', r.badge);
    const b = document.createElement('strong');
    b.textContent = r.label;
    const t = document.createElement('span');
    t.dataset.tone = r.tone;
    appendColoured(t, (r.tone === 'on' ? '' : r.badge + ' · ') + (r.text || ''));
    sum.append(dot, b, t);
    const more = document.createElement('div');
    const hasDetails = Boolean(r.stamp || r.lines.length);
    more.hidden = !hasDetails || !expanded.has(r.label);
    if (hasDetails) sum.setAttribute('aria-expanded', String(!more.hidden));
    else sum.disabled = true;
    for (const line of r.lines) {
      const p = document.createElement('p');
      appendColoured(p, line);
      more.append(p);
    }
    const foot = [r.stamp, r.hidden ? '+' + r.hidden + ' weitere im Laufstatus (Bots)' : ''].filter(Boolean).join(' · ');
    if (foot) {
      const p = document.createElement('p');
      p.className = 'today-foot';
      p.textContent = foot;
      more.append(p);
    }
    sum.addEventListener('click', () => {
      more.hidden = !more.hidden;
      sum.setAttribute('aria-expanded', String(!more.hidden));
    });
    row.append(sum, more);
    list.append(row);
    if (focused === r.label) sum.focus({preventScroll:true});
  }
}

const cachedRead = file => read(raw(file), true);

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
    // Nothing is read before the password gate is open.
    if (document.getElementById('app')?.hidden || view.hidden || document.hidden || Date.now() - last < 300000) return;
    last = Date.now();
    const results = await Promise.all(FILES.map(async ([label, file, fn]) => {
      try {return [label, fn(await cachedRead(file))];} catch {return [label, fn(null)];}
    }));
    render(card, todayModel(results));
  };
  new MutationObserver(() => refresh()).observe(view, {attributes: true, attributeFilter: ['hidden', 'class']});
  const app = document.getElementById('app');
  if (app) new MutationObserver(() => refresh()).observe(app, {attributes: true, attributeFilter: ['hidden']});
  document.addEventListener('visibilitychange', () => refresh());
  setInterval(() => refresh(), 60000);
  refresh();
}

if (typeof document !== 'undefined') {
  // Styles live here, not in index.html: test fixtures pin index.html line numbers.
  const style = document.createElement('style');
  style.textContent = '#paper-status-panel>summary output span{transform:none}' +
    '@media(max-width:899px){#app #view-command.accounts-only:not([hidden]){display:flex;flex-direction:column;min-width:0}}' +
    '#app #view-command.accounts-only>#meridian-today{display:block;order:1}' +
    '#app #view-command.accounts-only>#meridian-today:is([data-tone=warn],[data-tone=off]){order:0}' +
    '.meridian-today .today-missing{color:var(--reading-muted,#afc1d4);line-height:1.55}' +
    '.meridian-today[data-tone=off] [data-today-head]{color:#ff909d}' +
    '.meridian-today .today-sum:disabled{cursor:default}' +
    '.meridian-today .today-sum strong:after{float:right;margin-right:.65rem;color:#9bc9ff}' +
    '.meridian-today .today-sum[aria-expanded=false] strong:after{content:"+"}' +
    '.meridian-today .today-sum[aria-expanded=true] strong:after{content:"−"}' +
    '.meridian-today[data-tone=warn]{border-color:var(--reading-alert,#ffcc85)}' +
    '.meridian-today [data-today-head]{font-weight:600}' +
    '.meridian-today[data-tone=warn] [data-today-head],.meridian-today .today-alarm{color:var(--reading-alert,#ffcc85)}' +
    '.meridian-today[data-tone=on] [data-today-head]{color:var(--reading-positive,#83ddb3)}' +
    '.meridian-today [data-today-rows] p{margin:.35rem 0;font-size:.9rem;line-height:1.35}' +
    '.meridian-today .today-sum span[data-tone=warn]{color:var(--reading-alert,#ffcc85)}' +
    '.meridian-today .today-row{border-top:1px solid rgba(255,255,255,.06);border-left:3px solid #8a94a6;padding-left:.6rem;margin:.15rem 0;border-radius:0 6px 6px 0}' +
    '.meridian-today .today-row[data-tone=on]{border-left-color:var(--reading-positive,#83ddb3)}' +
    '.meridian-today .today-row[data-tone=warn]{border-left-color:var(--reading-alert,#ffcc85);background:rgba(255,204,133,.09)}' +
    '.meridian-today .today-row[data-tone=off]{border-left-color:#ff7b7b;background:rgba(255,123,123,.1)}' +
    '.meridian-today .today-row[data-tone=unknown]{background:rgba(138,148,166,.07)}' +
    '.meridian-today b.today-num-pos{color:var(--reading-positive,#83ddb3);font-weight:600}' +
    '.meridian-today b.today-num-neg{color:#ff8f8f;font-weight:600}' +
    '.meridian-today [data-today-head]{padding:.15rem .55rem;border-radius:999px;background:rgba(138,148,166,.15)}' +
    '.meridian-today[data-tone=on] [data-today-head]{background:rgba(131,221,179,.14)}' +
    '.meridian-today[data-tone=warn] [data-today-head]{background:rgba(255,204,133,.16)}' +
    '.meridian-today .today-sum span[data-tone=off],.meridian-today .today-row i[data-tone=off]+strong{color:#ff8f8f}' +
    '.meridian-today .today-row i[data-tone=off]{background:#ff7b7b}' +
    '.meridian-today .today-sum{all:unset;box-sizing:border-box;width:100%;min-height:44px;display:flex;flex-wrap:wrap;column-gap:.5rem;row-gap:.1rem;align-items:center;padding:.45rem 0;cursor:pointer;font-size:.9rem;line-height:1.35}' +
    '.meridian-today .today-sum:focus-visible{outline:2px solid var(--reading-positive,#83ddb3);outline-offset:2px}' +
    '.meridian-today .today-sum strong{flex:1 1 auto}' +
    '.meridian-today .today-sum span{flex:1 0 100%;padding-left:1.05rem;color:var(--text-muted,#aab4c3)}' +
    '.meridian-today .today-row i{flex:0 0 .65rem;height:.65rem;border-radius:50%;background:#8a94a6;align-self:center}' +
    '.meridian-today .today-row i[data-tone=on]{background:var(--reading-positive,#83ddb3)}' +
    '.meridian-today .today-row i[data-tone=warn]{background:var(--reading-alert,#ffcc85)}' +
    '.meridian-today .today-row p{margin:.1rem 0 .3rem 1.05rem;font-size:.8rem;line-height:1.35;color:var(--text-muted,#aab4c3)}' +
    '.meridian-today .today-row p::before{content:\'– \'}' +
    '.meridian-today .today-row p.today-foot{font-size:.74rem;opacity:.75;margin-bottom:.5rem}' +
    '.meridian-today .today-row p.today-foot::before{content:none}' +
    '#pionex-liquidation-status details>summary{cursor:pointer;font-weight:600;margin:.4rem 0}' +
    '#whale-copy .wc-idle{color:var(--text-muted,#aab4c3);margin:.3rem 0}' +
    '#paper-status-panel [data-status-rows] details[data-strategy]{all:unset;display:block;margin:.15rem 0 0}' +
    '#paper-status-panel [data-status-rows] details[data-strategy]>summary{display:inline-block;cursor:pointer;font-size:.8rem;color:var(--accent,#8ab4ff);padding:.35rem 0;list-style:none}' +
    '#paper-status-panel [data-status-rows] details[data-strategy]>summary::-webkit-details-marker{display:none}' +
    '#paper-status-panel [data-status-rows] details[data-strategy]>summary::after{content:\' ▸\'}' +
    '#paper-status-panel [data-status-rows] details[data-strategy][open]>summary::after{content:\' ▾\'}' +
    '#paper-status-panel [data-status-rows] details[data-strategy]>p{font-size:.82rem;margin:.15rem 0}' +
    '#paper-status-legacy{margin-top:.6rem}' +
    '#paper-status-legacy>summary{cursor:pointer;font-weight:600;padding:.6rem 0;color:var(--text-muted,#aab4c3)}' +
    '#paper-status-legacy>summary[data-tone=warn]{color:var(--reading-alert,#ffcc85)}' +
    '.ledger-stale{color:var(--reading-alert,#ffcc85)}';
  document.head.append(style);
  mount('view-command', document.getElementById('command-portfolio'), 'meridian-today',
    'Nur Demo und Paper · Details unter Bots → Fokusstrategien · Laufstatus');
  // Strategien: aktive Demo-Strategien zuerst, vor den älteren Paper-Bots.
  mount('view-strategies', document.getElementById('strategy-load-status'), 'meridian-today-strategies',
    'Demo-Strategien · ältere Paper-Bots folgen darunter, veraltete Meldungen im Strategiearchiv');
}

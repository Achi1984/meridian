import {appAccess} from './app-access.js?v=B20-M11-FIX11';

export const SPOT_DISCOVERY_SOURCE = 'https://api.github.com/repos/Achi1984/meridian/contents/spot-discovery.json?ref=paper-dashboard-data';
export const FORWARD_PAPER_SOURCE = 'https://api.github.com/repos/Achi1984/meridian/contents/emerging-spot-paper.json?ref=paper-dashboard-data';
export const FIRST_SAMPLE_SOURCE = 'https://api.github.com/repos/Achi1984/meridian/contents/spot-discovery-first-sample.json?ref=paper-dashboard-data';
const PAPER_STALE_MS = 30 * 60 * 1000;
const viennaTime = new Intl.DateTimeFormat('de-AT', {
  timeZone: 'Europe/Vienna', day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit'
});
const STALE_AFTER_MS = 2 * 60 * 60 * 1000;
const text = value => typeof value === 'string' && value.trim() ? value : 'nicht verfügbar';
const count = value => Number.isSafeInteger(value) && value >= 0 ? String(value) : 'nicht verfügbar';
function bandCoverage(band) {
  const available = band?.available, eligible = band?.eligible;
  if (!Number.isSafeInteger(available) || !Number.isSafeInteger(eligible) ||
      available < 0 || available > eligible) return 'unbekannt';
  return available + ' von ' + eligible;
}
const arrayCount = value => Array.isArray(value) ? String(value.length) : 'nicht verfügbar';
function emergingCoverage(assets, min, max) {
  const result = {total:0, noBreakout:0, watchlist:0, history:0, unavailable:0, unknown:0};
  for (const asset of assets) {
    if (!Number.isSafeInteger(asset?.rank) || asset.rank < min || asset.rank > max) continue;
    result.total++;
    if (asset.emerging === 'not_observed') result.noBreakout++;
    else if (asset.emerging === 'watchlist_liquidity_unknown') result.watchlist++;
    else if (asset.emerging === 'insufficient_history') result.history++;
    else if (asset.emerging === 'volume_unavailable') result.unavailable++;
    else result.unknown++;
  }
  return result;
}
function signalSummary(report) {
  const included = report.signals.length, total = report.signalCount;
  const invalid = report.signals.filter(signal => !signal || typeof signal !== 'object' ||
    Array.isArray(signal) || typeof signal.id !== 'string' || !signal.id.trim() ||
    typeof signal.type !== 'string' || !signal.type.trim()).length;
  const dataStatus = invalid ? ' · Einträge unvollständig oder ungültig: ' + invalid : '';
  const scope = 'Signalhistorie (alle Typen und Ränge) · ';
  if (!Number.isSafeInteger(total) || total < 0)
    return scope + 'Signalanzahl unbekannt · im Snapshot enthalten: ' + included + dataStatus;
  if (total < included)
    return scope + 'Signalanzahl widersprüchlich · gemeldet: ' + total + ' · enthalten: ' + included + dataStatus;
  if (total > included)
    return scope + 'Signale gemeldet: ' + total + ' · enthalten: ' + included + ' · Signalliste unvollständig' + dataStatus;
  return scope + 'Signale gemeldet: ' + total + ' · Anzahl vollständig' + dataStatus;
}
const number = value => typeof value === 'number' && Number.isFinite(value)
  ? value.toLocaleString('de-AT', {maximumFractionDigits:8}) : 'nicht verfügbar';
const availability = value => value && typeof value === 'object'
  ? text(value.status) + (value.reason ? ' · Grund: ' + text(value.reason) : '') : text(value);
const market = value => value && typeof value === 'object' && typeof value.exchange === 'string' &&
  typeof value.symbol === 'string' && typeof value.quote === 'string'
  ? [text(value.exchange), text(value.symbol), text(value.quote)].join(' · ') : availability(value);

const quantityFormat = new Intl.NumberFormat('de-AT', {maximumSignificantDigits:15});
const proceedsFormat = new Intl.NumberFormat('de-AT', {minimumFractionDigits:2, maximumFractionDigits:6});
const validAmount = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const clockStamp = value => Number.isSafeInteger(value) && value > 0 && value <= 8640000000000000
  ? viennaTime.format(value) + ' Wien' : null;
function elapsed(ms) {
  if (!Number.isSafeInteger(ms) || ms < 0) return null;
  if (ms < 1000) return ms + ' ms';
  const seconds = Math.floor(ms / 1000);
  if (seconds < 60) return (ms / 1000).toLocaleString('de-AT', {maximumFractionDigits:3}) + ' s';
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return minutes + ' min ' + (seconds % 60) + ' s';
  const hours = Math.floor(minutes / 60);
  return hours < 24 ? hours + ' h ' + (minutes % 60) + ' min'
    : Math.floor(hours / 24) + ' T ' + (hours % 24) + ' h';
}

function snapshot(value) {
  if (!value || value.schemaVersion !== 1 || !value.coverage ||
      typeof value.coverage !== 'object' || Array.isArray(value.coverage) ||
      !Array.isArray(value.assets) || !Array.isArray(value.signals) ||
      !(value.observedAt === null || (typeof value.observedAt === 'string' &&
        Number.isFinite(Date.parse(value.observedAt))))) throw Error('snapshot');
  return value;
}

async function boundedFirstSample(response, signal) {
  if (!response.ok) throw Error('unavailable');
  const length = response.headers?.get?.('content-length');
  if (length != null && (!/^\d+$/.test(length) || Number(length) > 64000)) throw Error('size');
  const reader = response.body?.getReader();
  if (!reader) throw Error('body');
  let bytes = 0, data = '';
  const decoder = new TextDecoder('utf-8', {fatal:true});
  try {
    while (true) {
      if (signal.aborted) throw Error('aborted');
      const {done, value} = await reader.read();
      if (signal.aborted) throw Error('aborted');
      if (done) break;
      bytes += value.byteLength;
      if (bytes > 64000) throw Error('size');
      data += decoder.decode(value, {stream:true});
    }
    return JSON.parse(data + decoder.decode());
  } finally {
    try { Promise.resolve(reader.cancel()).catch(() => {}); } catch {}
    reader.releaseLock?.();
  }
}

const firstSampleText = value => typeof value === 'string' && value.trim() && value.length <= 256
  ? value.trim() : null;
const firstSampleTime = value => typeof value === 'string' && value.length <= 64 &&
  Number.isFinite(Date.parse(value)) && Date.parse(value) > 0 ? Date.parse(value) : null;
function currentEvidenceComplete(current, observed, symbol) {
  const rank = current.rank, venue = firstSampleText(current.route?.exchange);
  const pair = firstSampleText(current.route?.symbol), ticker = symbol?.toUpperCase();
  const rankTime = firstSampleTime(current.rankObservedAt);
  const barEnd = current.barEndMs;
  return Number.isSafeInteger(rank) && rank >= 101 && rank <= 1000 &&
    current.rankBand === (rank <= 500 ? '101-500' : '501-1000') &&
    ticker && ((venue === 'okx' && pair === ticker + '-USDT') ||
      (venue === 'binance' && pair === ticker + 'USDT')) &&
    typeof current.rankObservedAt === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/i.test(current.rankObservedAt) &&
    rankTime !== null && rankTime <= observed && observed - rankTime <= 60 * 60 * 1000 &&
    Number.isSafeInteger(barEnd) && barEnd > 0 && barEnd % 300000 === 0 &&
    barEnd <= observed && observed - barEnd <= 10 * 60 * 1000;
}
const sampleLabels = Object.freeze({
  no_sample:'Stichprobe nicht belegt',
  unavailable:'Erstbewertung nicht verfügbar',
  no_match:'Kein Regel-Treffer',
  provisional:'Vorläufiger Kandidat',
  cooldown:'Treffer durch Sperrzeit zurückgestellt',
  duplicate:'Bereits beobachtet',
  unknown_rank:'Rang nicht belegt',
  policy_excluded:'Vom Radar ausgeschlossen',
  gaps:'Unzureichende Daten',
  ambiguous_identity:'Identität nicht eindeutig',
  insufficient_evidence:'Unzureichende Daten',
  conflicting_history:'Widersprüchliche Daten',
  unknown_prior_cooldown:'Frühere Sperrzeit unbekannt'
});

export function breadthEntryComparison(accounts) {
  const original = accounts?.original?.decisions;
  const filtered = accounts?.noUsdPegsAndBreadth?.decisions;
  if (![original, filtered].every(book => book && typeof book === 'object' && !Array.isArray(book))) return null;
  let entries = 0, rejected = 0, missing = 0;
  for (const [id, decision] of Object.entries(original)) {
    if (!decision || !['paper_entry','skipped'].includes(decision.status)) return null;
    if (decision.status !== 'paper_entry') continue;
    const match = filtered[id];
    if (!match || match.asset !== decision.asset || match.detectedAt !== decision.detectedAt ||
        !['paper_entry','skipped'].includes(match.status)) return null;
    entries++;
    if (match.status !== 'skipped') continue;
    if (match.reason === 'no_majority') rejected++;
    if (['no_contemporaneous_snapshot','insufficient_coverage'].includes(match.reason)) missing++;
  }
  return {entries,rejected,missing};
}

function mountTop100Comparison(section, add, fetchImpl, now) {
  const journal = 'https://raw.githubusercontent.com/Achi1984/meridian/paper-dashboard-data/top100-runner-breadth.json';
  const variants = [
    ['original', 'Original'],
    ['noUsdPegs', 'Ohne USD-Stablecoins'],
    ['noUsdPegsAndBreadth', 'Ohne USD-Stablecoins + Marktbreite']
  ];
  const formatter = new Intl.NumberFormat('de-AT', {minimumFractionDigits:2, maximumFractionDigits:2});
  const time = new Intl.DateTimeFormat('de-AT', {timeZone:'Europe/Vienna', day:'2-digit',
    month:'2-digit', hour:'2-digit', minute:'2-digit'});
  const amount = value => typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value) && Number.isFinite(Number(value))
    ? formatter.format(Number(value))+' USDT' : 'unbekannt';
  const count = n => Number.isSafeInteger(n) && n >= 0 ? n : 'unbekannt';
  const panel = add(section, 'details', '');
  panel.id = 'top100-paper-comparison';
  add(panel, 'summary', 'Top 100 · Drei Paperkonten');
  const status = add(panel, 'p', '');
  status.setAttribute('role','status');
  const list = add(panel, 'div', '');
  const link = add(panel, 'a', 'Paperjournal auf GitHub');
  link.href = 'https://github.com/Achi1984/meridian/blob/paper-dashboard-data/top100-runner-breadth.json';
  let busy = false;
  async function refresh(){
    if (!section.open || !panel.open || busy) return;
    busy = true;
    try {
      status.textContent = 'Konten werden geladen …';
      const response = await fetchImpl(journal, {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (!Number.isSafeInteger(data.asOf) || data.asOf <= 0 || data.asOf > now()+60000 ||
          !variants.every(([id]) => data.summary?.[id] && typeof data.summary[id].complete === 'boolean')) throw Error();
      list.replaceChildren();
      for (const [id,label] of variants) {
        const a = data.summary[id];
        const row = add(list,'section','');
        add(row,'h4',label);
        add(row,'p','Kontowert '+amount(a.complete ? a.liquidationEquityUSDT : null)+' · Netto '+amount(a.complete ? a.netUSDT : null));
        add(row,'p',count(a.open)+' offen · '+count(a.closed)+' abgeschlossen');
        add(row,'small','Größter beobachteter Rückgang '+amount(a.observedMaxDrawdownUSDT)+
          ' · Netto ohne besten Coin '+amount(a.complete ? a.netExBestAssetUSDT : null));
        if (!a.complete) add(row,'p','Bewertung unvollständig');
      }
      const comparison = breadthEntryComparison(data.accounts);
      add(list,'p',comparison ? 'Einstiege im Original: '+comparison.entries+
        ' · Davon ohne Marktmehrheit ausgelassen: '+comparison.rejected+
        ' · Wegen fehlender Marktbreitendaten ausgelassen: '+comparison.missing
        : 'Vergleich der Einstiege nicht verfügbar.');
      status.textContent = 'Stand '+time.format(data.asOf)+' Wien'+(now()-data.asOf > 1800000 ? ' · veraltet' : '');
    } catch {
      list.replaceChildren();
      status.textContent = 'Paperjournal derzeit nicht verfügbar.';
    } finally { busy = false; }
  }
  panel.addEventListener('toggle', refresh);
  return refresh;
}

export function mountSpotDiscovery(section, {fetchImpl = fetch, now = Date.now,
  schedule = setTimeout, cancel = clearTimeout, access = appAccess} = {}) {
  const doc = section.ownerDocument;
  const add = (parent, tag, value) => {
    const node = doc.createElement(tag);
    node.textContent = value;
    parent.append(node);
    return node;
  };
  add(section, 'style', '#spot-discovery-section{min-width:0;overflow-wrap:anywhere}' +
    '#spot-discovery-section .spot-discovery-list{list-style:none;padding:0;margin:0}' +
    '#spot-discovery-section .spot-discovery-list li{border-top:1px solid #34465b;padding:10px 0}' +
    '#spot-discovery-section .spot-discovery-list p{margin:4px 0}' +
    '#spot-discovery-section .spot-paper-counts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem 1rem;margin:.75rem 0}' +
    '#spot-discovery-section .spot-paper-counts dt{font-size:.875em}' +
    '#spot-discovery-section .spot-paper-counts dd{margin:0;font-weight:650;font-variant-numeric:tabular-nums}' +
    '#spot-discovery-section .spot-band-readiness{display:grid;grid-template-columns:auto 1fr;gap:.35rem .75rem;margin:.5rem 0}' +
    '#spot-discovery-section .spot-band-readiness dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}' +
    '#spot-discovery-section .spot-first-sample{min-width:0;overflow-wrap:anywhere;border-top:1px solid #34465b;padding:.5rem 0}' +
    '#spot-discovery-section .spot-first-sample p{margin:.25rem 0}' +
    '#spot-discovery-section .spot-first-sample>[role=status]{color:var(--text);font-weight:600;line-height:1.45}' +
    '#spot-discovery-section .spot-first-sample>p+p{color:var(--muted);font-size:.875rem}' +
    '#spot-discovery-section button{min-height:44px;max-width:100%}');
  const refreshComparison = mountTop100Comparison(section, add, fetchImpl, now);
  const sample = add(section, 'section', '');
  sample.className = 'spot-first-sample';
  sample.setAttribute('aria-label', 'Radar-Erstbewertung');
  add(section, 'p', 'Marktbeobachtung · nur lesend, keine Handelsfreigabe.');
  add(section, 'p', 'Snapshot-Daten belegen keine kontinuierliche 5-/15-Minuten-Überwachung ' +
    'oder Handelsfreigabe. Marktzuordnung und Volumen belegen weder Liquidität noch Handelbarkeit; ' +
    'Abdeckung ist nicht für operative Nutzung bestätigt.');
  const status = add(section, 'p', 'Noch kein Snapshot abgerufen.');
  status.setAttribute('role', 'status');
  const paper = add(section, 'section', '');
  paper.setAttribute('aria-label', 'Paper-Depots');
  const content = add(section, 'div', '');
  const button = add(section, 'button', 'Snapshot aktualisieren');
  button.type = 'button';
  const rankPageSize = 25;
  let visibleRankLimit = rankPageSize;
  let emergingDetails;
  let last = null, failed = false, ageTimer = null;
  let paperReport = null, paperFailed = false, paperTimer = null;
  let firstSample = null, sampleState = 'locked', sampleRequest = null, sampleGeneration = 0, sampleTimer = null;
  let refreshQueued = false;

  function renderFirstSample() {
    if (sampleTimer !== null) cancel(sampleTimer);
    sampleTimer = null;
    const wasOpen = sample.querySelector?.('details')?.open === true;
    sample.replaceChildren();
    const line = add(sample, 'p', '');
    line.setAttribute('role', 'status');
    const setStatus = label => { line.textContent = 'Radar · ' + label; };
    if (!firstSample) {
      const states = {locked:'Meridian entsperren für die Erstbewertung.',loading:'Erstbewertung wird geladen …',
        absent:'Noch keine Erstbewertung veröffentlicht.'};
      setStatus(states[sampleState] || 'Erstbewertung nicht verfügbar.');
      return;
    }
    const observed = firstSampleTime(firstSample.observedAt);
    const age = observed === null ? null : now() - observed;
    if (age === null || age < 0) { setStatus('Zeitpunkt der Erstbewertung unbekannt oder zukünftig.'); return; }
    const stale = age >= STALE_AFTER_MS;
    const mainObserved = firstSampleTime(last?.observedAt);
    const current = firstSample.assessment;
    const symbol = firstSampleText(current.assetIdentity?.symbol);
    const id = firstSampleText(current.assetIdentity?.id);
    const ranked = Number.isSafeInteger(current.rank) && current.rank >= 101 && current.rank <= 1000;
    const rank = ranked ? '#' + current.rank : 'Rang unbekannt';
    const short = name => name.length > 18 ? name.slice(0, 17) + '…' : name;
    let label = Object.hasOwn(sampleLabels,current.status) ? sampleLabels[current.status] : 'Unzureichende Daten';
    if (current.status === 'provisional' || current.status === 'no_match') {
      const candidate = current.status === 'provisional';
      if (!id || !symbol || !ranked || current.decision?.status !== (candidate ? 'candidate' : 'no_match') ||
          current.decision?.rawMatch !== candidate || !currentEvidenceComplete(current, observed, symbol))
        label = 'Unzureichende Daten';
    }
    if (stale) label = 'Erstbewertung veraltet';
    else if (failed || mainObserved === null) label = 'Zugehöriger Snapshot nicht verfügbar';
    else if (mainObserved !== observed) label = 'Erstbewertung und Snapshot stimmen nicht überein';
    if (!stale) sampleTimer = schedule(renderFirstSample, STALE_AFTER_MS - age);
    const rankUnverified = current.status === 'unknown_rank' || current.status === 'ambiguous_identity';
    const rankLabel = rankUnverified ? null : rank;
    setStatus([short(symbol?.toUpperCase() || id || 'Coin unbekannt'), rankLabel, clockStamp(observed), label].filter(Boolean).join(' · '));

    const prior = firstSample.previousAssessment;
    const origin = prior?.firstAvailable?.observedAtMs, available = prior?.firstAvailable?.availableAtMs;
    const checked = prior?.receiptCheckedAtMs;
    const priorSymbol = firstSampleText(prior?.assetIdentity?.symbol), priorId = firstSampleText(prior?.assetIdentity?.id);
    const confirmed = prior?.status === 'confirmed' && priorId && priorSymbol &&
      prior.decision?.status === 'candidate' && prior.decision.rawMatch === true &&
      Number.isSafeInteger(prior.rank) && prior.rank>=101 && prior.rank<=1000 &&
      prior.rankBand === (prior.rank<=500 ? '101-500' : '501-1000') &&
      firstSampleText(prior.route?.exchange) && firstSampleText(prior.route?.symbol) &&
      /^[a-f0-9]{40}$/.test(prior.firstAvailable?.commit || '') &&
      clockStamp(origin) && clockStamp(available) && clockStamp(checked) &&
      clockStamp(prior.barEndMs) && prior.barEndMs<=origin &&
      firstSampleTime(prior.rankObservedAt)!==null && firstSampleTime(prior.rankObservedAt)<=origin &&
      origin <= available && available <= checked && checked <= observed;
    if (confirmed) add(sample,'p','Frühere bestätigte Warnung · ' + short(priorSymbol.toUpperCase()) +
      ' · Erstveröffentlichung des Kandidaten: ' + clockStamp(available));
    if (!id && !confirmed) return;
    const details = add(sample, 'details', '');
    details.open = wasOpen;
    add(details, 'summary', 'Identität und Route');
    const identity = item => {
      const venue = firstSampleText(item.route?.exchange), pair = firstSampleText(item.route?.symbol);
      return (firstSampleText(item.assetIdentity?.symbol) || 'Symbol unbekannt') + ' · ID: ' +
        (firstSampleText(item.assetIdentity?.id) || 'unbekannt') + ' · Route: ' +
        (venue && pair ? venue + ' / ' + pair : 'unbekannt');
    };
    add(details, 'p', 'Aktuell · ' + identity(current));
    if (rankUnverified && Number.isSafeInteger(current.rank) && current.rank > 0) {
      add(details, 'p', 'Gemeldeter Rang (unbestätigt): #' + current.rank);
    }
    if (confirmed) add(details, 'p', 'Frühere Warnung · ' + identity(prior));
  }

  function clearFirstSample() {
    sampleGeneration++;
    sampleRequest?.abort();
    sampleRequest = null;
    firstSample = null;
    refreshQueued = false;
    sampleState = access.getToken() ? 'unavailable' : 'locked';
    renderFirstSample();
  }
  access.registerReader(clearFirstSample, () => {
    if (!section.open) return;
    if (button.disabled) refreshQueued = true;
    else refresh();
  });
  renderFirstSample();

  async function refreshFirstSample() {
    const token = access.getToken();
    if (!token) { clearFirstSample(); return; }
    const generation = ++sampleGeneration;
    const controller = new AbortController();
    sampleRequest = controller;
    const timeout = setTimeout(() => controller.abort(), 10000);
    firstSample = null;
    sampleState = 'loading';
    renderFirstSample();
    try {
      const response = await fetchImpl(FIRST_SAMPLE_SOURCE, {
        method:'GET', cache:'no-store', credentials:'omit', redirect:'error', referrerPolicy:'no-referrer',
        headers:{accept:'application/vnd.github.raw+json'}, signal:controller.signal
      });
      if (generation !== sampleGeneration || access.getToken() !== token || controller.signal.aborted) return;
      if (response.status === 404) { sampleState = 'absent'; return; }
      const value = await boundedFirstSample(response, controller.signal);
      if (generation !== sampleGeneration || access.getToken() !== token || controller.signal.aborted) return;
      if (!value || value.protocol !== 'sampled-first-sample-v1' || value.mode !== 'observe_only' ||
          !value.assessment || typeof value.assessment !== 'object' || Array.isArray(value.assessment)) throw Error('invalid');
      firstSample = value;
      sampleState = 'ready';
    } catch {
      if (generation !== sampleGeneration) return;
      firstSample = null;
      sampleState = 'unavailable';
    } finally {
      clearTimeout(timeout);
      if (generation === sampleGeneration) { sampleRequest = null; renderFirstSample(); }
    }
  }

  function renderPaper() {
    if (paperTimer !== null) cancel(paperTimer);
    paperTimer = null;
    paper.replaceChildren();
    add(paper, 'h4', 'Paper-Depots');
    if (!paperReport) {
      add(paper, 'p', paperFailed ? 'Depotbericht derzeit nicht verfügbar.' : 'Noch kein Depotbericht abgerufen.');
      return;
    }
    const {generatedAt, source, counts, quoteFeed, lastObservation} = paperReport;
    const age = now() - generatedAt;
    const stale = paperFailed || age >= PAPER_STALE_MS;
    const stamp = viennaTime.format(generatedAt) + ' Wien';
    add(paper, 'p', (stale ? 'Letzter Stand · ' : 'Stand · ') + stamp +
      (paperFailed ? ' · Abruf fehlgeschlagen' : stale ? ' · veraltet' : ''));
    if (!stale) paperTimer = schedule(renderPaper, PAPER_STALE_MS - age);
    const sourceLabel = {partial:'teilweise erfasst', complete:'vollständig erfasst', stale:'veraltet',
      unavailable:'nicht verfügbar'}[source?.status] || 'nicht verfügbar';
    add(paper, 'p', 'Scanner · ' + sourceLabel +
      (source?.status === 'complete' && source.stale === true ? ' · Quelldaten veraltet' : ''));
    if (!lastObservation && source?.status === 'unavailable' &&
        !Object.values(counts).some(value => Number.isSafeInteger(value) && value > 0)) {
      add(paper, 'p', 'Noch kein Scannerstand für die Depots verfügbar.');
      return;
    }
    const stats = add(paper, 'dl', '');
    stats.className = 'spot-paper-counts';
    for (const [label, key] of [['Erkannte Signale','detected'],['Warten auf Kaufkurs','awaitingQuote'],
        ['Eröffnete Paper-Einstiege','paperOpened'],['Ausstehende Verkäufe','pendingExit']]) {
      const metric = add(stats, 'div', '');
      add(metric, 'dt', label);
      add(metric, 'dd', count(counts[key]));
    }
    for (const [policy, label] of [['hold7','7 Tage'], ['hold30','30 Tage'], ['hold90','90 Tage'], ['trend','Trend-Ausstieg']]) {
      const arm = paperReport.arms?.[policy];
      if (!arm || arm.currency !== 'USDC') continue;
      const holdings = Array.isArray(arm.holdings) ? arm.holdings.filter(h => h?.exitDepth) : [];
      const pending = Array.isArray(paperReport.pendingExits)
        ? paperReport.pendingExits.filter(p => p?.policy === policy && p.rightCensored === true) : [];
      if (!holdings.length && !pending.length && !arm.lastExit) continue;
      const group = add(paper, 'details', '');
      add(group, 'summary', label + ' · Verkauf');
      for (const holding of holdings) {
        const depth = holding.exitDepth;
        add(group, 'strong', text(holding.assetId));
        const quoteStamp = clockStamp(depth.sourceTime);
        if (depth.status === 'observed' && validAmount(depth.sellableQuantity) &&
            validAmount(depth.heldQuantity) && quoteStamp && depth.sourceTime <= generatedAt) {
          add(group, 'p', 'Verkaufbar bei Beobachtung: ' + quantityFormat.format(depth.sellableQuantity) +
            ' von ' + quantityFormat.format(depth.heldQuantity) + ' · ' + quoteStamp);
          if (validAmount(depth.netProceeds))
            add(group, 'p', 'Netto für die verkaufbare Menge: ' + proceedsFormat.format(depth.netProceeds) + ' USDC');
          if (validAmount(depth.lotDust) && depth.lotDust > 0)
            add(group, 'p', 'Rest unter Losgröße: ' + quantityFormat.format(depth.lotDust));
        } else add(group, 'p', 'Verkaufbare Menge unbekannt');
      }
      for (const item of pending) {
        const duration = elapsed(item.waitingMs);
        add(group, 'p', text(item.assetId) + ' · Verkauf ausstehend' + (duration ? ' seit ' + duration : ''));
      }
      const exit = arm.lastExit;
      if (exit) {
        const stamp = clockStamp(exit.exitedAt);
        add(group, 'strong', 'Letzter Paper-Verkauf · ' + text(exit.assetId));
        if (validAmount(exit.netProceeds))
          add(group, 'p', 'Nettoerlös: ' + proceedsFormat.format(exit.netProceeds) + ' USDC' + (stamp ? ' · ' + stamp : ''));
        const bidDelay = elapsed(exit.bidDelayMs), fillDelay = elapsed(exit.fillDelayMs);
        if (bidDelay) add(group, 'p', 'Bis zum ausreichenden Kaufgebot: ' + bidDelay);
        if (fillDelay) add(group, 'p', 'Bis zum Paper-Verkauf: ' + fillDelay);
      }
    }
    if (lastObservation?.sourceTime != null && Number.isSafeInteger(lastObservation.sourceTime) &&
        lastObservation.sourceTime > 0 && lastObservation.sourceTime <= generatedAt) {
      const name = quoteFeed?.source === 'okx-eea-public-depth' ? 'OKX Europe · ' : '';
      add(paper, 'p', 'Letzter beobachteter Kurs · ' + name + viennaTime.format(lastObservation.sourceTime) + ' Wien');
    } else add(paper, 'p', 'Noch keine bestätigte Kursbeobachtung.');
  }
  renderPaper();

  async function refreshPaper() {
    try {
      const response = await fetchImpl(FORWARD_PAPER_SOURCE, {
        cache:'no-store', credentials:'omit', headers:{Accept:'application/vnd.github.raw+json'},
        signal:AbortSignal.timeout(10000)
      });
      if (!response.ok) throw Error('unavailable paper report');
      const data = await response.json();
      if (data?.schema !== 'EMERGING_SPOT_PAPER_FORWARD_V2' ||
          !Number.isSafeInteger(data.generatedAt) || data.generatedAt <= 0 ||
          data.generatedAt > now() || (paperReport && data.generatedAt < paperReport.generatedAt) ||
          !data.source || !data.counts || Array.isArray(data.counts) || typeof data.counts !== 'object')
        throw Error('invalid paper report');
      paperReport = data;
      paperFailed = false;
    } catch { paperFailed = true; }
    renderPaper();
  }

  function updateStatus(report) {
    if (ageTimer !== null) cancel(ageTimer);
    ageTimer = null;
    const timestamp = report.observedAt === null ? null : Date.parse(report.observedAt);
    const age = timestamp === null ? null : now() - timestamp;
    const freshness = age === null ? 'Datenstand nicht verfügbar'
      : age < 0 ? 'Datenstand liegt in der Zukunft; Uhrzeit prüfen'
      : age >= STALE_AFTER_MS ? 'Veraltet (mindestens 2 Stunden alt)' : 'Datenstand jünger als 2 Stunden';
    const observed = timestamp === null ? 'nicht verfügbar' : report.observedAt;
    status.textContent = 'Beobachtet: ' + observed + ' · ' + freshness +
      (failed ? ' · Abruf fehlgeschlagen; letzter Snapshot angezeigt' : '');
    if (age !== null && age >= 0 && age < STALE_AFTER_MS)
      ageTimer = schedule(() => updateStatus(report), STALE_AFTER_MS - age);
  }
  function render(report) {
    updateStatus(report);
    renderFirstSample();
    const readinessOpen = emergingDetails?.open === true;
    content.replaceChildren();
    const coverage = report.coverage;
    add(content, 'h4', 'Abdeckung');
    add(content, 'p', 'Status: ' + text(coverage.status) + ' · Seiten: ' +
      (Array.isArray(coverage.pages) ? coverage.pages.length : 'nicht verfügbar') +
      ' · Assets: ' + count(coverage.uniqueAssets));
    const rankCoverage = coverage.rankCoverage;
    const rankSummary = rankCoverage?.status === 'complete' ? 'Ränge 1–1.000 vollständig'
      : rankCoverage?.status === 'partial'
        ? 'Ränge 1–1.000 unvollständig (' + count(rankCoverage.observedAssets) + '/1.000 Assets)'
        : 'Rangabdeckung nicht verfügbar';
    const priceFreshness = coverage.priceFreshness;
    add(content, 'p', 'Scanner · ' + rankSummary + ' · Snapshot-Preise: aktuell ' +
      count(priceFreshness?.current) + ' · veraltet ' + count(priceFreshness?.stale) +
      ' · unbekannt ' + count(priceFreshness?.unknown));
    const bands = [['101–500', emergingCoverage(report.assets, 101, 500)],
      ['501–1.000', emergingCoverage(report.assets, 501, 1000)]];
    add(content, 'h4', 'Breakout-Auswertung');
    const readiness = add(content, 'dl', '');
    readiness.className = 'spot-band-readiness';
    for (const [label, band] of bands) {
      add(readiness, 'dt', 'Rang ' + label);
      add(readiness, 'dd', band.total
        ? (band.noBreakout + band.watchlist) + ' von ' + band.total + ' auswertbar'
        : 'Keine Coins erfasst');
    }
    const shortHistory = bands.reduce((sum, [, band]) => sum + band.history, 0);
    if (shortHistory) add(content, 'p', 'Tageshistorie zu kurz: ' + shortHistory +
      (shortHistory === 1 ? ' Coin' : ' Coins'));
    add(content, 'p', signalSummary(report));
    emergingDetails = add(content, 'details', '');
    emergingDetails.open = readinessOpen;
    add(emergingDetails, 'summary', 'Auswertung nach Ergebnis');
    for (const [label, band] of bands)
      add(emergingDetails, 'p', 'Rang ' + label + ' · Kein Breakout: ' + band.noBreakout +
        ' · Watchlist (Liquidität unbekannt): ' + band.watchlist +
        ' · Unzureichende Historie: ' + band.history + ' · Volumen nicht verfügbar: ' + band.unavailable +
        ' · Ergebnis unbekannt: ' + band.unknown);
    const persistenceDays = report.assets.map(asset => asset && typeof asset === 'object' &&
      Number.isSafeInteger(asset.persistenceDays) && asset.persistenceDays >= 0
      ? asset.persistenceDays : null);
    const historyKnown = persistenceDays.filter(days => days !== null);
    const historyRows = report.assets.length;
    add(content, 'p', 'Tageshistorie (UTC) im Snapshot · ≥1 Tag: ' +
      historyKnown.filter(days => days >= 1).length + '/' + historyRows +
      ' · ≥3 Tage: ' + historyKnown.filter(days => days >= 3).length + '/' + historyRows +
      ' · unbekannt: ' + (historyRows - historyKnown.length) + '/' + historyRows +
      ' · ≥3 Tage = messbare Historie, kein Einstieg/keine Neulistung.');
    if (Array.isArray(coverage.pages) && coverage.pages.length) {
      for (const page of coverage.pages) {
        if (!page || typeof page !== 'object') continue;
        if (page.status !== 'ok') add(content, 'p', 'Seite ' + count(page.page) + ': ' +
          text(page.status) + ' · ' + text(page.error));
      }
    } else add(content, 'p', 'Seitenabdeckung nicht verfügbar.');
    add(content, 'p', 'Veraltete Assets: ' + arrayCount(coverage.staleAssets) +
      ' · Duplikate: ' + arrayCount(coverage.duplicateIds));
    const interval = coverage.interval;
    add(content, 'p', 'Intervalle bei Snapshot-Erstellung verfügbar: ' + count(interval?.available) +
      ' / ' + count(interval?.eligible) + ' · nicht verfügbar: ' + count(interval?.unavailable) +
      ' · Listings: ' + availability(coverage.listings));
    add(content, 'p', 'Intervall-Stichprobe im Snapshot · Rang 101–500: ' +
      bandCoverage(interval?.byBand?.top500) + ' · Rang 501–1.000: ' +
      bandCoverage(interval?.byBand?.top1000));
    add(content, 'p', 'Fähigkeiten laut Snapshot · Kontinuierliche Intervalle: ' +
      availability(coverage.capabilities?.continuousIntervals) + ' · Märkte Rang 101–1000: ' +
      availability(coverage.capabilities?.markets101To1000) + ' · Liquidität: ' +
      availability(coverage.capabilities?.liquidity));
    if (coverage.status !== 'complete') add(content, 'p',
      'Unvollständige oder unbekannte Abdeckung belegt keine Abwesenheit von Assets.');
    if (report.signals.length) add(content, 'h4', 'Signale');
    for (const signal of report.signals) {
      if (!signal || typeof signal !== 'object') {
        add(content, 'p', 'Signal nicht verfügbar.');
        continue;
      }
      add(content, 'p', 'ID: ' + text(signal.id) + ' · ' + text(signal.type) + ' · ' + market(signal.market) + ' · ' +
        text(signal.reason) + ' · Erstbeobachtung: ' + text(signal.firstObservedAt));
      add(content, 'p', 'Ereignis: ' + text(signal.eventId) + ' · Erkannt: ' + text(signal.detectedAt) +
        ' · Rang bei Erkennung: ' + count(signal.rank) + ' · Rang beobachtet: ' + text(signal.rankObservedAt) +
        ' · Marktstatus: ' + text(signal.marketStatus) + ' · Grund: ' + text(signal.marketReason));
      add(content, 'p', 'Kursbeobachtung (keine Aussage zu Liquidität oder Handelbarkeit): ' +
        number(signal.quote?.price) + ' ' + text(signal.quote?.currency) + ' · Quelle: ' +
        text(signal.quote?.source) + ' · Zeitpunkt: ' + text(signal.quoteAt) +
        ' · Status: ' + text(signal.quoteStatus) + ' · Grund: ' + text(signal.quoteReason));
    }
    add(content, 'h4', 'Rangliste und Gründe');
    if (!report.assets.length) add(content, 'p', 'Keine Asset-Daten verfügbar.');
    const list = add(content, 'ol', '');
    list.className = 'spot-discovery-list';
    const assets = report.assets.filter(asset => asset && typeof asset === 'object')
      .slice().sort((a, b) => (Number.isFinite(a.rank) ? a.rank : Infinity) -
        (Number.isFinite(b.rank) ? b.rank : Infinity));
    if (report.assets.length && !assets.length) add(content, 'p', 'Asset-Daten nicht verfügbar.');
    function appendAsset(asset) {
      const item = add(list, 'li', '');
      const detail = add(item, 'details', '');
      add(detail, 'summary', '#' + count(asset.rank) + ' · ' + text(asset.symbol) + ' · ' +
        text(asset.name) + ' · ' + text(asset.reason));
      add(detail, 'p', 'ID: ' + text(asset.id) + ' · Band: ' + text(asset.band) + ' · Eintritt: ' + text(asset.entry));
      add(detail, 'p', 'Beobachtet: ' + text(asset.observedAt) + ' · Quellenfrische: ' +
        (asset.fresh === true ? 'bei Scan aktuell' : asset.fresh === false ? 'veraltet oder unbekannt' : 'nicht verfügbar'));
      add(detail, 'p', 'Preis: ' + number(asset.metrics?.priceUsd) + ' USD · 24h-Volumen: ' +
        number(asset.metrics?.volume24hUsd) + ' USD · Marktkapitalisierung: ' + number(asset.metrics?.marketCapUsd) + ' USD');
      add(detail, 'p', 'Relative Stärke zu BTC (24h): ' + number(asset.metrics?.relativeStrengthPct) +
        ' Prozentpunkte · Liquidität: ' + number(asset.metrics?.liquidityUsd) + ' USD');
      add(detail, 'p', 'Kandidatenstatus bei Snapshot-Erstellung (keine Handelsfreigabe): ' + availability(asset.candidateStatus) + ' · Wrapper-Identität: ' +
        text(asset.wrapperIdentity) + ' · Emerging: ' + text(asset.emerging) +
        ' · Erneute Stärke: ' + text(asset.renewedStrength));
      const previous = Array.isArray(asset.history) ? asset.history.filter(h => h &&
        typeof h.date === 'string' && h.date < (report.observedAt || '').slice(0, 10) &&
        Number.isSafeInteger(h.rank) && h.rank > 0).sort((a,b) => b.date.localeCompare(a.date))[0] : null;
      const movement = Number.isSafeInteger(asset.rankMovement) ? asset.rankMovement
        : previous && Number.isSafeInteger(asset.rank) && asset.rank > 0 ? previous.rank - asset.rank : null;
      add(detail, 'p', movement !== null
        ? 'Rangänderung' + (asset.rankMovementReferenceAt ? ' seit ' + text(asset.rankMovementReferenceAt)
          : previous ? ' seit ' + previous.date : ' zum vorherigen Tagessnapshot') +
          ': ' + (movement > 0 ? '+' : '') + movement + ' Plätze (positiv = aufgestiegen)'
        : 'Rangänderung: nicht verfügbar');
      add(detail, 'p', 'Intervallstatus bei Snapshot-Erstellung: ' + text(asset.intervals?.status) +
        ' · Grund: ' + text(asset.intervals?.reason) + ' · Markt: ' + market(asset.intervals?.market) +
        ' · Intervall beobachtet: ' + text(asset.intervals?.observedAt));
      for (const [label, candle] of [['5 Minuten', asset.intervals?.fiveMinute], ['15 Minuten', asset.intervals?.fifteenMinute]]) {
        add(detail, 'p', label + ' (Snapshot): Schluss ' + number(candle?.closeQuote) +
          ' · Volumen ' + number(candle?.volumeQuote) + ' ' + text(asset.intervals?.market?.quote) +
          ' · Zeitraum ' + text(candle?.startAt) + ' – ' + text(candle?.endAt));
      }
    }
    let shown = 0;
    function appendUntil(limit) {
      while (shown < Math.min(limit, assets.length)) appendAsset(assets[shown++]);
    }
    appendUntil(visibleRankLimit);
    if (shown < assets.length) {
      const more = add(content, 'button', '');
      more.type = 'button';
      function updateLabel() {
        more.textContent = 'Weitere ' + Math.min(rankPageSize, assets.length - shown) + ' Coins anzeigen';
      }
      updateLabel();
      more.addEventListener('click', () => {
        visibleRankLimit += rankPageSize;
        appendUntil(visibleRankLimit);
        if (shown < assets.length) updateLabel();
        else more.hidden = true;
      });
    }
  }

  async function refresh() {
    if (button.disabled) return;
    button.disabled = true;
    void refreshComparison();
    const paperRequest = refreshPaper();
    const samplePromise = refreshFirstSample();
    try {
      const response = await fetchImpl(SPOT_DISCOVERY_SOURCE, {
        cache: 'no-store', credentials: 'omit',
        headers: {Accept: 'application/vnd.github.raw+json'}, signal: AbortSignal.timeout(10000)
      });
      if (response.status === 404 && !last) {
        status.textContent = 'Snapshot noch nicht verfügbar.';
        return;
      }
      if (!response.ok) throw Error('fetch');
      const report = snapshot(await response.json());
      if (last?.observedAt && report.observedAt &&
          Date.parse(report.observedAt) < Date.parse(last.observedAt)) throw Error('older snapshot');
      last = report;
      failed = false;
      render(report);
    } catch {
      if (last) { failed = true; render(last); }
      else status.textContent = 'Snapshot derzeit nicht abrufbar oder ungültig.';
    } finally {
      await paperRequest;
      await samplePromise;
      button.disabled = false;
      if (refreshQueued && section.open && access.getToken()) {
        refreshQueued = false;
        refresh();
      }
    }
  }
  section.addEventListener('toggle', () => { if (section.open) refresh(); });
  button.addEventListener('click', refresh);
  return refresh;
}

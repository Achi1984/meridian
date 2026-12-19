const HALF_HOUR = 30 * 60 * 1000;
// Readable prices: 2 decimals from 1,000 up, more only for small prices (e.g. DOGE).
const priceLarge = new Intl.NumberFormat('de-AT', {maximumFractionDigits: 2});
const priceSmall = new Intl.NumberFormat('de-AT', {maximumSignificantDigits: 6});
const price = {format: v => (Math.abs(v) >= 1000 ? priceLarge : priceSmall).format(v)};
const percent = new Intl.NumberFormat('de-AT', {maximumFractionDigits: 2});
const vienna = new Intl.DateTimeFormat('de-AT', {
  dateStyle: 'short', timeStyle: 'short', timeZone: 'Europe/Vienna'
});

function breachLabel(row) {
  if (!row || !['bot', 'position'].includes(row.kind) ||
      !['LONG', 'SHORT', 'NEUTRAL'].includes(row.side) || typeof row.symbol !== 'string' || !row.symbol ||
      ![row.markPrice, row.liquidationPrice, row.distancePct].every(Number.isFinite) ||
      row.markPrice <= 0 || row.liquidationPrice <= 0 || row.distancePct >= 10) return null;
  const kind = row.kind === 'bot' ? 'Bot' : 'Position';
  const id = row.id == null ? '' : ' …' + String(row.id).slice(-6);
  const buffer = row.distancePct <= 0 ? 'Liquidationsgrenze erreicht' :
    (row.distancePct > 9.99 ? '< 10' : percent.format(row.distancePct)) + ' % Abstand';
  let side = row.side;
  if (side === 'NEUTRAL') {
    if (row.direction === 'LONG') side = 'Neutral · Untergrenze';
    if (row.direction === 'SHORT') side = 'Neutral · Obergrenze';
  }
  return row.symbol + ' · ' + side + ' · ' + kind + id + ' · ' + buffer +
    ' · Markpreis ' + price.format(row.markPrice) + ' · Liquidation ' + price.format(row.liquidationPrice);
}

export function liquidationNotice(monitor, now) {
  const unknown = 'Liquidationsüberwachung unvollständig';
  const at = Date.parse(monitor?.checkedAt);
  const result = {title: unknown, detail: '', alerts: [], historical: [], expiresAt: null};
  if (!Number.isFinite(at) || at > now) {
    result.detail = 'Kein geprüfter aktueller Datenstand.';
    return result;
  }
  result.detail = 'Prüfung am ' + vienna.format(at) + ' Wien.';
  const stale = now - at >= HALF_HOUR;
  if (!stale) result.expiresAt = at + HALF_HOUR;
  const usable = !stale && ['OK', 'ALERT', 'PARTIAL', 'ALERT_PARTIAL'].includes(monitor.status)
    && monitor.thresholdPct === 10 && Array.isArray(monitor.alerts);
  const labels = Array.isArray(monitor.alerts) ? monitor.alerts.map(breachLabel).filter(Boolean) : [];
  if (usable) result.alerts = labels;
  else if (stale) {
    result.detail += ' Datenstand veraltet.';
    result.historical.push(...labels);
  }
  if (Array.isArray(monitor.unresolvedAlerts)) {
    for (const row of monitor.unresolvedAlerts) {
      const label = breachLabel(row);
      const seen = Date.parse(row?.lastObservedAt);
      if (label) result.historical.push(label + (Number.isFinite(seen) ? ' · ' + vienna.format(seen) + ' Wien' : ''));
    }
  }
  const complete = usable && monitor.coverageComplete === true &&
    ['OK', 'ALERT'].includes(monitor.status) && Number.isSafeInteger(monitor.checkedCount) &&
    monitor.checkedCount >= labels.length && monitor.unknownCount === 0 &&
    labels.length === monitor.alerts.length && !result.historical.length &&
    (monitor.status === 'ALERT') === (labels.length > 0);
  if (result.alerts.length) {
    result.title = 'Liquidationswarnung · unter 10 % Abstand';
    if (!complete) result.detail += ' Überwachung unvollständig.';
  } else if (complete) {
    result.title = 'Kein Liquidationsabstand unter 10 %';
  }
  if (usable && Number.isSafeInteger(monitor.checkedCount) && monitor.checkedCount >= 0)
    result.detail += ' Geprüft: ' + monitor.checkedCount + '.';
  if (!complete && Number.isSafeInteger(monitor.unknownCount) && monitor.unknownCount > 0)
    result.detail += ' Ohne belastbare Daten: ' + monitor.unknownCount + '.';
  return result;
}

export function mountPionexLiquidationWarning(doc, parent, now = Date.now) {
  const section = doc.createElement('section');
  section.id = 'pionex-liquidation-status';
  section.className = 'card';
  section.setAttribute('aria-label', 'Pionex-Liquidationsüberwachung');
  parent.prepend(section);
  let timer;
  function update(monitor) {
    clearTimeout(timer);
    const notice = liquidationNotice(monitor, now());
    section.setAttribute('data-tone', notice.alerts.length ? 'danger' : notice.title === 'Liquidationsüberwachung unvollständig' ? 'warn' : 'quiet');
    const heading = doc.createElement('strong');
    heading.textContent = notice.title;
    heading.setAttribute('role', notice.alerts.length ? 'alert' : 'status');
    if (notice.alerts.length) heading.className = 'paper-loss';
    const detail = doc.createElement('p');
    detail.textContent = notice.detail;
    section.replaceChildren(heading, detail);
    for (const [rows, historical] of [[notice.alerts, false], [notice.historical, true]]) {
      if (!rows.length) continue;
      const list = doc.createElement('ul');
      for (const text of rows) {
        const item = doc.createElement('li');
        item.textContent = text;
        list.append(item);
      }
      if (historical) {
        // Past warnings stay available, but folded: current alerts above are never folded.
        const box = doc.createElement('details');
        const label = doc.createElement('summary');
        label.textContent = 'Frühere Warnungen (' + rows.length + ') · aktueller Abstand unbekannt';
        box.append(label, list);
        section.append(box);
      } else section.append(list);
    }
    const settings = doc.createElement('a');
    settings.href = './push/';
    settings.textContent = 'Push-Warnungen einrichten';
    section.append(settings);
    if (notice.expiresAt !== null) timer = setTimeout(() => update(monitor), Math.max(1, notice.expiresAt - now()));
  }
  update(null);
  return {update, dispose() { clearTimeout(timer); section.remove(); }};
}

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

const reasons = new Map([
  ['FUTURES_LITE','Futures Lite außerhalb der Grid-Prüfung'],
  ['LITE_ID','Futures Lite · Zuordnung nicht eindeutig'],
  ['LITE_SYMBOL','Futures Lite · Kontrakt nicht bestätigt'],
  ['LITE_SIDE','Futures Lite · Richtung nicht bestätigt'],
  ['LITE_BOUND','Futures Lite · Liquidationspreis fehlt oder widerspricht sich'],
  ['LITE_MARK','Futures Lite · kein aktueller Markpreis'],
  ['BOT_OMITTED','Bot-Einträge ohne auswertbaren Datensatz'],
  ['POSITION_OMITTED','Futures-Positionen ohne auswertbaren Datensatz'],
  ['TIME','Zeitstempel fehlt, ist ungültig oder veraltet'],
  ['IDENTITY','Kennung fehlt'],
  ['BOT_MARK','Markpreis für Bot nicht eindeutig bestätigt'],
  ['POSITION_MARK','Markpreis für Position nicht eindeutig bestätigt'],
  ['SIDE','Richtung unklar'],
  ['BOUNDARY','Liquidationsgrenze fehlt oder ist ungültig'],
  ['DISTANCE','Abstand nicht berechenbar']
]);

// Older gateways have no reason counts. Only attribute a verified exclusion
// when the exact same successful read accounts for every unknown row.
export function monitorForSnapshot(data) {
  const monitor = data?.pionexLiquidationMonitor ?? null;
  const sync = data?.pionexAccountSync, account = data?.pionexAccount;
  const feed = account?.walletBotRisk, scope = feed?.supportedScope;
  const lite = account?.liteSources;
  // Only explain missing evidence from this very same successful account read.
  if (monitor?.unknownReasons?.LITE_SYMBOL > 0 && sync?.status === 'OK' &&
      Number.isFinite(Date.parse(monitor.attemptAt)) && monitor.attemptAt === sync.lastAttemptAt &&
      monitor.attemptAt === sync.lastSuccessAt && lite?.contracts === 0 &&
      lite.list === 'NULL_RESULTS' && lite.accountDetail === 'NULL_POSITIONS')
    return {...monitor, liteListsUnavailable:true};
  if (!monitor || monitor.unknownReasons != null || sync?.status !== 'OK' ||
      !Number.isFinite(Date.parse(monitor.attemptAt)) || monitor.attemptAt !== sync.lastAttemptAt ||
      monitor.attemptAt !== sync.lastSuccessAt || scope?.exclusionsVerified !== true ||
      !Number.isSafeInteger(scope.excludedRows) || scope.excludedRows <= 0 ||
      scope.excludedRows !== monitor.unknownCount || feed.unsupportedRows !== scope.excludedRows ||
      !Number.isSafeInteger(feed.normalizedRows) || feed.normalizedRows < 0 ||
      feed.apiRows !== feed.normalizedRows + scope.excludedRows ||
      account.futuresPositionOmittedCount !== 0 || account.futuresPositionsComplete !== true ||
      !Number.isSafeInteger(account.futuresPositionCount) || account.futuresPositionCount < 0 ||
      monitor.checkedCount !== feed.normalizedRows + account.futuresPositionCount) return monitor;
  return {...monitor, unknownReasons:{FUTURES_LITE:scope.excludedRows}};
}

function reasonText(monitor) {
  const counts = monitor.unknownReasons;
  if (!counts || typeof counts !== 'object' || Array.isArray(counts)) return '';
  const entries = Object.entries(counts);
  if (!entries.every(([key,n]) => reasons.has(key) && Number.isSafeInteger(n) && n > 0) ||
      entries.reduce((sum,[,n]) => sum+n,0) !== monitor.unknownCount) return '';
  return entries.map(([key,n]) => n+' × '+reasons.get(key)).join(' · ');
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
  if (usable && Array.isArray(monitor.references)) for (const ref of monitor.references) {
    if (!Number.isFinite(ref?.expiresAt) || ref.expiresAt<=now || ref.kind!=='reference') continue;
    result.expiresAt=Math.min(result.expiresAt,ref.expiresAt);
    const gap=Number.isFinite(ref.distancePct)?percent.format(ref.distancePct)+' %':'Kurs fehlt';
    result.detail+=' '+ref.symbol+' '+ref.direction+' · manueller Vergleich bis '+vienna.format(ref.expiresAt)+
      ' Wien · USDT-M statt COIN-M · Referenz '+price.format(ref.referencePrice)+' USDT · Abstand '+gap+
      (Number.isFinite(ref.distancePct)&&ref.distancePct<10?' · Warnschwelle unterschritten.':'.');
  }
  const stress=monitor.liteStress;
  if(usable&&!complete&&Number.isSafeInteger(stress?.at)&&stress.at<=at&&now-stress.at<900000&&
     Array.isArray(stress.warnings)&&stress.warnings.length){
    if(Array.isArray(stress.assumed)&&stress.assumed.some(id=>stress.warnings.includes(id)))
      result.detail+=' Annahme für BTC COIN-M: Gewinn und Verlust in BTC.';
    result.detail+=' Futures Lite · Modellwarnung: 10 % Gegenbewegung könnten den Einsatz aufbrauchen. Liquidationspreis in Pionex prüfen.';
    result.expiresAt=Math.min(result.expiresAt,stress.at+900000);
  }
  const change=monitor.liteChange;
  if(usable&&!complete&&Number.isSafeInteger(change?.at)&&change.at<=at&&now-change.at<900000){
    result.detail+=' Futures Lite · '+(change.kind==='margin'?'Dynamische Margin':'Einsatz')+
      ' geändert um '+vienna.format(change.at)+' Wien. Liquidationsabstand in Pionex prüfen.';
    result.expiresAt=Math.min(result.expiresAt,change.at+900000);
  }
  const lite=monitor.liteCoverage;
  if (usable && Number.isSafeInteger(lite?.total) && lite.total>0 &&
      Number.isSafeInteger(lite.checked) && lite.checked>=0 && lite.checked<=lite.total)
    result.detail += ' Futures Lite: '+lite.checked+' von '+lite.total+' geprüft.';
  if (!complete && Number.isSafeInteger(monitor.unknownCount) && monitor.unknownCount > 0)
    result.detail += ' Ohne belastbare Daten: ' + monitor.unknownCount + '.';
  if (usable && ['PARTIAL','ALERT_PARTIAL'].includes(monitor.status) && monitor.unknownCount > 0) {
    const explanation = reasonText(monitor);
    if (explanation) result.detail += ' '+explanation+'.';
    if (monitor.liteListsUnavailable && monitor.unknownReasons?.LITE_SYMBOL > 0)
      result.detail += ' Pionex lieferte weder die Bot-Liste noch die Positionsliste im Kontodetail. Bitte Liquidationspreis und Margin direkt in Pionex prüfen.';
  }
  return result;
}

export function mountPionexLiquidationWarning(doc, parent, now = Date.now) {
  const section = doc.createElement('section');
  section.id = 'pionex-liquidation-status';
  section.className = 'card';
  section.setAttribute('aria-label', 'Pionex-Liquidationsüberwachung');
  parent.prepend(section);
  let timer;
  function update(monitor, snapshot) {
    if (snapshot && snapshot.pionexLiquidationMonitor === monitor) monitor = monitorForSnapshot(snapshot);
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

// Standalone wallet evidence never contributes to equity, coverage or orders.
export function pionexReadNotice(sync,now){
  const empty={text:'',until:Infinity};
  if(sync?.status!=='ERROR')return empty;
  const labels={spot:'Spot',futures:'Futures',positions:'Positionen',wallet:'Wallet'};
  const date=t=>new Date(t).toLocaleString('de-AT',{timeZone:'Europe/Vienna',dateStyle:'short',timeStyle:'short'})+' Wien';
  const lines=['Pionex · Kontoabgleich unvollständig'];
  const last=Date.parse(sync.lastSuccessAt);
  if(Number.isFinite(last)&&last<=now)lines.push('Letzter erfolgreicher Kontoabgleich '+date(last));
  const reads=sync.readStatus;
  if(reads){
    for(const [key,name] of Object.entries(labels)){
      const code=reads[key];
      const label=code==='OK'?'Antwort erhalten':code==='pionex_read_api_APIKEY_EXPIRED'?'Schlüssel abgelaufen':'nicht bestätigt';
      lines.push(name+' – '+label);
    }
  }else if(/^pionex_read_api_APIKEY_EXPIRED(?:$|:)/.test(sync.error))lines.push('API-Schlüssel als abgelaufen gemeldet');
  const w=sync.walletObservation,t=Date.parse(w?.observedAt),until=t+900000;
  if(reads?.wallet==='OK'&&t<=now&&now<until&&Number.isFinite(w.totalInUsdt)&&w.totalInUsdt>=0){
    lines.push('Einzelabruf der Wallet vom '+date(t)+' · '+w.totalInUsdt.toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2})+' USDT · außerhalb der Gesamtsumme. Risiko ungeprüft.');
    return {text:lines.join(' · '),until};
  }
  return {...empty,text:lines.join(' · ')};
}

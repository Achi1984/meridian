const hour = 3600000;
const unavailable = () => ['unknown', 'Nicht verfügbar', 'Kein gültiger Paperbericht'];
const number = new Intl.NumberFormat('de-AT', { maximumFractionDigits: 2 });
const time = new Intl.DateTimeFormat('de-AT', { timeZone:'Europe/Vienna', dateStyle:'short', timeStyle:'short' });
const arms = ['control','exception'];
const timestamp = value => Number.isSafeInteger(value) && value > 0;
const nonnegative = value => Number.isSafeInteger(value) && value >= 0;

export function hybridStatus(report, now = Date.now()) {
  if (!report || report.version !== 'btc-hybrid-short-exception-v1' || report.instrument !== 'BTC-USDT-SWAP') return unavailable();
  const {start, end, through, announcedAt, asOf, publication, phase, hourly, gaps, catchups} = report;
  if (![start,end,through,announcedAt,asOf].every(timestamp) || start % hour || end !== start + 672*hour ||
      announcedAt >= start || asOf < announcedAt || asOf > now || through < start || through > end ||
      !Array.isArray(hourly) || hourly.length !== (through-start)/hour ||
      !Array.isArray(gaps) || !Array.isArray(catchups) || !nonnegative(report.signals?.missingDataHours)) return unavailable();
  const hours = hourly.length;
  const planned = 'Geplant ' + time.format(start) + ' bis ' + time.format(end) + ' Wien';
  const stale = now - asOf > 2*hour;
  if (publication === null && phase === 'scheduled' && !hours && report.publicationStatus === 'awaiting_remote_observation') {
    return ['warn',stale ? 'Veraltet' : 'Angekündigt','Startnachweis ausständig',asOf,[planned]];
  }
  if (!publication || !/^[0-9a-f]{64}$/.test(report.announcementVersion) ||
      publication.announcementVersion !== report.announcementVersion || !/^[0-9a-f]{40}$/.test(publication.remoteCommit) ||
      !timestamp(publication.observedAt) || publication.observedAt < announcedAt || publication.observedAt > asOf ||
      start-publication.observedAt < 48*hour || !['verified','verified_waiting_for_start'].includes(report.publicationStatus)) return unavailable();
  const missing = report.signals.missingDataHours;
  const validInterval = event => event && timestamp(event.from) && timestamp(event.through) &&
    event.from >= start && event.from < event.through && event.through <= end &&
    !(event.from % hour) && !(event.through % hour) && timestamp(event.observedAt) &&
    event.through <= event.observedAt && event.observedAt <= asOf;
  if (!gaps.every(g => validInterval(g) && g.unevaluatedHours === (g.through-g.from)/hour) ||
      !catchups.every(c => validInterval(c) && c.through <= through && c.hours === (c.through-c.from)/hour) ||
      (phase === 'blocked' ? !missing || gaps.at(-1)?.from !== through || gaps.at(-1)?.unevaluatedHours !== missing : missing !== 0)) return unavailable();
  const counts = 'Aktuell fehlend: ' + missing + ' Std. · Lückenmeldungen: ' + gaps.length +
    ' · Nachgeholt: ' + catchups.reduce((n,c) => n+c.hours, 0) + ' Std.';
  if (!hours) {
    if (!['scheduled','blocked'].includes(phase)) return unavailable();
    const label = stale || now-start > 2*hour ? 'Veraltet' : phase === 'blocked' ? 'Datenlücke' : 'Wartet auf erste Teststunde';
    return ['warn',label,'0/672 gemeinsame Stunden',asOf,[planned,counts]];
  }
  if (!['forward','final','blocked'].includes(phase) || (phase === 'final') !== (through === end)) return unavailable();
  function validAccount(a) {
    return a && Number.isFinite(a.totalNet) && Number.isFinite(a.maxDrawdown) && a.maxDrawdown >= 0 &&
      typeof a.fundingVerified === 'boolean';
  }
  if (!hourly.every((h,i) => h?.hour === start+i*hour && h.through === h.hour+hour &&
      timestamp(h.observedAt) && h.through <= h.observedAt && h.observedAt <= asOf &&
      arms.every(k => validAccount(h.accounts?.[k])))) return unavailable();
  const paired = hourly.at(-1).accounts;
  if (!arms.every(k => validAccount(report.results?.[k]) && ['totalNet','maxDrawdown','fundingVerified']
      .every(field => report.results[k][field] === paired[k][field]))) return unavailable();
  const late = stale || now-through > 2*hour;
  const label = phase === 'final' ? 'Beendet' : late ? 'Veraltet' : phase === 'blocked' ? 'Datenlücke' : 'Aktiv';
  const details = [planned,'Ausgewertet ' + time.format(start) + ' bis ' + time.format(through) + ' Wien',counts];
  for (const [k,name] of [['control','Kontrolle'],['exception','Short-Ausnahme']]) {
    details.push(name + ': Netto ' + number.format(paired[k].totalNet) + ' USDT · Max. Rückgang ' +
      number.format(100*paired[k].maxDrawdown) + ' %' + (paired[k].fundingVerified ? '' : ' · Funding unvollständig, Werte geschätzt'));
  }
  return [label === 'Beendet' ? 'off' : label === 'Aktiv' ? 'on' : 'warn',label,
    hours + '/672 gemeinsame Stunden' + (phase === 'blocked' ? ' · Datenlücke' : '') + ' · Stand',through,details];
}

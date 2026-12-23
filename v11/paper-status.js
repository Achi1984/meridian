const api = 'https://api.github.com/repos/Achi1984/meridian';
export const raw = name => api + '/contents/' + name + '?ref=paper-dashboard-data';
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

async function fetchJson(url, isRaw) {
  const response = await fetch(url,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(12000),
    headers:{Accept:isRaw?'application/vnd.github.raw+json':'application/vnd.github+json'}});
  if (!response.ok) throw Error('unavailable');
  return response.json();
}
// One read per URL per 290 s for all cards (GitHub allows 60 unauthenticated API calls per hour).
// If a refresh fails (e.g. rate limit), the last good answer is reused for up to 30 minutes.
const readCache = new Map();
export function read(url, isRaw=false) {
  const key = (isRaw ? 'raw:' : 'api:') + url;
  const hit = readCache.get(key);
  const now = Date.now();
  if (hit && now - hit.at < 290000) return hit.promise;
  const promise = fetchJson(url, isRaw).then(value => {
    readCache.set(key, {at: now, promise: Promise.resolve(value), good: value, goodAt: now});
    return value;
  }, error => {
    if (hit?.good !== undefined && now - hit.goodAt < 1800000) return hit.good;
    readCache.delete(key);
    throw error;
  });
  readCache.set(key, {...hit, at: now, promise});
  return promise;
}
export function clearReadCache() { readCache.clear(); }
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

const quartileName = 'BTC-Einstiegsfilter · Original / Quartil';
const quartileAnchor = 'btc-entry-quartile';

function quartileDecision(snapshot, through, key, openSide) {
  const unknown='Stundenentscheidung nicht verfügbar';
  if (!snapshot || snapshot.hour!==through-hour || snapshot.through!==through ||
      !['bull','bear','neutral'].includes(snapshot.regime)) return unknown;
  const arm=snapshot.arms?.[key], setup=snapshot.setup;
  if (!arm || ![-1,0,1].includes(arm.positionBefore) || typeof arm.entered!=='boolean' ||
      typeof arm.exited!=='boolean' || typeof setup?.eligible!=='boolean' || typeof setup.reason!=='string') return unknown;
  const exits={gapStop:'Kurslücke am Stop',stop:'Stop erreicht',regimeAtOpen:'Regimewechsel bei Eröffnung'};
  if (arm.exited ? !Object.hasOwn(exits,arm.exitReason) : arm.exitReason!==null) return unknown;
  const sign={bull:1,bear:-1,neutral:0}[snapshot.regime];
  const expectedSide=arm.exited?0:arm.entered?sign:arm.positionBefore;
  if (expectedSide!==openSide || arm.entered!==(arm.decision==='accepted')) return unknown;
  let label;
  if (arm.reason==='occupied' && arm.decision==='noOpportunity' && arm.positionBefore!==0) {
    label=(arm.positionBefore===1?'Longposition':'Shortposition')+(arm.exited?' geschlossen':' gehalten');
  } else if (arm.positionBefore!==0 || (arm.exited && !arm.entered)) return unknown;
  else if (arm.reason==='entry' && arm.entered && setup.eligible && sign) {
    label=(sign===1?'Long-Einstieg':'Short-Einstieg')+' angenommen'+(arm.exited?', in derselben Stunde geschlossen':'');
  } else if (arm.reason==='quartile' && arm.decision==='rejected' && key==='quartile' && setup.eligible && sign) {
    label='Einstieg vom Quartilfilter abgelehnt';
  } else if (arm.reason==='neutral' && arm.decision==='noOpportunity' && !sign && !setup.eligible) {
    label='Kein Einstiegssignal: neutrales Marktregime';
  } else if (arm.reason==='setup' && arm.decision==='noOpportunity' && !setup.eligible && sign) {
    const reasons={'4h-Trend fehlt':'4-Stunden-Trend fehlt','Wartet auf Rücksetzer':'Rücksetzer fehlt',
      'Bestätigung fehlt':'Bestätigung fehlt'};
    label='Kein Einstiegssignal'+(Object.hasOwn(reasons,setup.reason)?': '+reasons[setup.reason]:'');
  } else if (arm.reason==='invalidOpen' && arm.decision==='noOpportunity' && setup.eligible && sign) {
    label='Kein Einstieg: Eröffnungskurs auf oder jenseits des Stops';
  } else return unknown;
  return label+(arm.exited?' ('+exits[arm.exitReason]+')':'');
}

export function quartileStatus(r, now = Date.now()) {
  if (r?.version !== 'btc-entry-quartile-forward-v1' || r.rules?.instrument !== 'BTC-USDT-SWAP' ||
      r.rules.hours !== 672 || r.rules.startCashUSDT !== 1000 ||
      !['original','quartile'].every(k => r.initialCashUSDT?.[k] === 1000)) return unavailable();
  const {announcedAt,start,end,through,asOf,proof,phase,coveredHours,catchupHours,pendingHours,batches,gaps} = r;
  if (![announcedAt,start,end,through,asOf].every(timestamp) || start !== (Math.floor(announcedAt/hour)+1)*hour ||
      end !== start+672*hour || through<start || through>end || through%hour ||
      coveredHours !== (through-start)/hour || !nonnegative(catchupHours) || catchupHours>coveredHours ||
      !nonnegative(pendingHours) || through+pendingHours*hour>end || asOf<announcedAt || asOf>now ||
      !/^[0-9a-f]{64}$/.test(r.announcementDigest) || !Array.isArray(batches) || !Array.isArray(gaps)) return unavailable();
  const planned = 'Testfenster ' + time.format(start) + ' bis ' + time.format(end) + ' Wien';
  const starting = 'Startkapital je Konto: ' + number.format(r.rules.startCashUSDT) + ' USDT';
  const noData = !coveredHours && !batches.length && r.accounts === null && r.comparison === null;
  const stale = now-asOf>2*hour || now-through>2*hour;
  if (proof === null && phase === 'announced' && noData && !pendingHours && !gaps.length) {
    return ['warn',stale?'Veraltet':'Angekündigt','Startnachweis ausständig',asOf,[planned,starting]];
  }
  if (!proof || proof.announcementDigest !== r.announcementDigest || !/^[0-9a-f]{40}$/.test(proof.commit) ||
      !timestamp(proof.observedAt) || proof.observedAt<announcedAt || proof.observedAt>=start || proof.observedAt>asOf) return unavailable();
  // asOf is sampled before downloading the batch. Its observedAt may legitimately follow asOf.
  let cursor=start, caught=0;
  for (const b of batches) {
    if (b?.first!==cursor || !timestamp(b.through) || b.through%hour || b.through<=cursor || b.through>through ||
        !timestamp(b.observedAt) || b.observedAt<b.through || b.observedAt>now || !nonnegative(b.catchupHours) ||
        b.catchupHours>(b.through-cursor)/hour || !/^[a-f0-9]{64}$/.test(b.receiptDigest)) return unavailable();
    cursor=b.through; caught+=b.catchupHours;
  }
  if (cursor!==through || caught!==catchupHours) return unavailable();
  let activeGaps=0;
  for (const g of gaps) {
    if (!g || !timestamp(g.first) || !timestamp(g.through) || g.first%hour || g.through%hour ||
        g.first<start || g.through<=g.first || g.through>end || !timestamp(g.firstObservedAt) ||
        !timestamp(g.lastObservedAt) || g.firstObservedAt<g.first || g.lastObservedAt<g.firstObservedAt ||
        g.lastObservedAt<g.through || g.lastObservedAt>now) return unavailable();
    if (g.recoveredAt==null) {
      if (g.first!==through || g.through!==through+pendingHours*hour) return unavailable();
      activeGaps++;
    } else if (!timestamp(g.recoveredAt) || g.recoveredAt<g.lastObservedAt || g.recoveredAt>now || g.through>through) return unavailable();
  }
  if (phase==='blocked' ? !pendingHours || activeGaps!==1 : pendingHours!==0 || activeGaps!==0) return unavailable();
  const progress=coveredHours+'/672 gemeinsame Stunden';
  const coverage='Ausstehend wegen Datenlücke: '+pendingHours+' Std. · Nachgeholt: '+catchupHours+' Std. · Lückenmeldungen: '+gaps.length;
  if (!coveredHours) {
    if (!noData || !['scheduled','blocked'].includes(phase)) return unavailable();
    return ['warn',stale?'Veraltet':phase==='blocked'?'Datenlücke':'Wartet auf erste Teststunde',
      progress+' · Start je 1.000 USDT',asOf,[planned,starting,coverage]];
  }
  if (!['observing','blocked','final'].includes(phase) || (phase==='final') !== (through===end)) return unavailable();
  const details=[planned,starting,'Ausgewertet bis '+time.format(through)+' Wien',coverage],summary=[];
  for (const [k,name,group] of [['original','Original','original'],['quartile','Quartil','standalone']]) {
    const a=r.accounts?.[k], compar=r.comparison?.[group];
    if (!a || !compar || ![a.equityUSDT,a.realizedNetUSDT,a.openNetUSDT,compar.totalNet].every(Number.isFinite) ||
        !nonnegative(a.closed) || ![-1,0,1].includes(a.openSide) || typeof a.fundingVerified!=='boolean' ||
        !Array.isArray(a.unverifiedFundingHours) || a.fundingVerified !== !a.unverifiedFundingHours.length ||
        (a.openSide===0 && a.openNetUSDT!==0) || a.closed!==compar.closed || compar.open!==(a.openSide===0?0:1) ||
        Math.abs(a.equityUSDT-1000-compar.totalNet)>1e-7 || Math.abs(a.realizedNetUSDT+a.openNetUSDT-compar.totalNet)>1e-7) return unavailable();
    summary.push(name+' '+number.format(a.equityUSDT)+' USDT');
    details.push(name+': Kontowert '+number.format(a.equityUSDT)+' USDT · Netto '+number.format(compar.totalNet)+
      ' USDT (realisiert '+number.format(a.realizedNetUSDT)+', offen '+number.format(a.openNetUSDT)+') · '+
      (a.openSide===0?'0 offen':a.openSide===1?'1 offen (Long)':'1 offen (Short)')+' · '+a.closed+' geschlossen'+
      (a.fundingVerified?'':' · Funding unvollständig, Werte geschätzt')+
      ' · Letzte Stunde: '+quartileDecision(r.latestDecision,through,k,a.openSide));
  }
  const label=phase==='final'?'Beendet':stale?'Veraltet':phase==='blocked'?'Datenlücke':'Aktiv';
  return [label==='Aktiv'?'on':label==='Beendet'?'off':'warn',label,summary.join(' · ')+' · '+progress+
    (phase==='blocked'?' · Datenlücke':'')+' · Stand',through,details];
}

const usd = new Intl.NumberFormat('de-AT', { maximumFractionDigits: 0 });
const signedUsd = v => (v > 0 ? '+' : v < 0 ? '−' : '') + usd.format(Math.abs(v)) + ' USD';
const DAY = 86400000;

// Funding spread V4, stage B (prospective paper; published monthly by v4-stage-b.yml).
export function v4StageBStatus(r, now = Date.now()) {
  const stamp = Date.parse(r?.generatedAt);
  if (r?.id !== 'PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-STAGE-B' || r.mode !== 'paper' || r.orders !== 0 ||
      !Number.isFinite(stamp) || stamp > now + 60000) return uncertain;
  if (r.status !== 'FINAL' && now - stamp > 45 * DAY) return ['warn', 'Stand veraltet', 'Letzter Monatsbericht', stamp];
  if (r.status === 'WAITING') return ['on', 'Wartet', 'Erste Monatsauswertung ab 09.02.2027 · 8 Coins · nur Paper', stamp];  // planned wait, nothing to check
  const s = r.summary;
  if (!['INTERIM', 'FINAL'].includes(r.status) || !s || ![s.net, s.stressNet, s.funding, s.costs].every(Number.isFinite) ||
      !Array.isArray(r.decisionMonths) || !r.decisionMonths.length) return uncertain;
  const ratio = Number.isFinite(s.fundingToCost) ? s.fundingToCost.toFixed(1).replace('.', ',') : '–';
  const head = 'Netto ' + signedUsd(s.net) + ' · bei Stresskosten ' + signedUsd(s.stressNet) + ' · Funding/Kosten ' + ratio;
  const details = ['Monate: ' + r.decisionMonths[0] + ' bis ' + r.decisionMonths.at(-1) + ' (Entscheidungen 2027-01 bis 2027-06)',
    'Funding ' + signedUsd(s.funding) + ' · Kosten ' + usd.format(s.costs) + ' USD · ' + s.roundTrips + ' Round-Trips',
    'Bestanden, wenn Netto bei Stresskosten > 0 und Funding/Kosten ≥ 1,5 · Live-Handel nicht freigegeben'];
  if (r.status === 'INTERIM') return ['on', 'Aktiv', 'Zwischenstand (wie bei Schließung jetzt): ' + head, stamp, details];
  const pass = r.decision === 'V4_STAGE_B_PASS_PAPER_ONLY';
  return ['off', pass ? 'Bestanden' : 'Nicht bestanden', head, stamp, details];
}

// The ledger provides net open PnL per agent, not individual positions.
// Winners offset the net result but never reduce the loss concentration denominator.
function cubrikOpenBreakdown(agents) {
  const amounts = agents.map(a => ({name: a.name, cents: Math.round(a.openUsd * 100)}));
  const net = amounts.reduce((n, a) => n + a.cents, 0);
  const losses = amounts.filter(a => a.cents < 0);
  const gross = losses.reduce((n, a) => n - a.cents, 0);
  const fmt = new Intl.NumberFormat('de-AT', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const money = n => (n < 0 ? '−' : n > 0 ? '+' : '') + fmt.format(Math.abs(n) / 100) + ' USD';
  const lines = ['Offen im Ledger · netto ' + money(net) + ' · Verlustsumme der Agents im Minus ' + money(-gross)];
  if (gross) {
    const largest = Math.min(...losses.map(a => a.cents));
    const leaders = losses.filter(a => a.cents === largest);
    const share = (100 * -largest / gross).toFixed(1).replace('.', ',');
    lines.unshift('Größter offener Verlust · ' + leaders.map(a => a.name.split(' (')[0]).join(' / ') +
      ' · ' + (leaders.length > 1 ? 'je ' : '') + money(largest) + ' · ' + share + ' % der offenen Verlustsumme');
  }
  return lines;
}

// cubrik demo agents (Meridian Aurum). Published by Claude after each check from the agents' own trades.
export function cubrikDemoStatus(r, now = Date.now()) {
  const stamp = Number(r?.asOf);
  if (r?.id !== 'MERIDIAN-AURUM-CUBRIK-DEMO' || r.account !== 'demo' || !Number.isSafeInteger(stamp) || stamp > now + 60000 ||
      !Array.isArray(r.agents) || !r.agents.length) return uncertain;
  const lines = [];
  for (const a of r.agents) {
    if (typeof a?.name !== 'string' || !Number.isInteger(a.trades) || a.trades < 0 ||
        !Number.isFinite(a.realizedUsd) || !Number.isFinite(a.openUsd)) return uncertain;
    lines.push(a.name + ': ' + a.trades + ' Trades · realisiert ' + signedUsd(a.realizedUsd) + ' · offen ' + signedUsd(a.openUsd) +
      ' · Summe ' + signedUsd(a.realizedUsd + a.openUsd) + (a.status ? ' · ' + a.status : ''));
  }
  // Keep the largest loss visible in the compact two-line view.
  const breakdown = cubrikOpenBreakdown(r.agents);
  if (breakdown.length > 1) lines.unshift(...breakdown);
  else lines.push(...breakdown);
  // Honest total: the single 10x Full Risk trade dominates the sum, so show the total without it too.
  const sumOf = list => list.reduce((sum, a) => sum + a.realizedUsd + a.openUsd, 0);
  const full = r.agents.find(a => a.key === 'full');
  if (full && r.agents.length > 1)
    lines.unshift('Alle Agents gesamt ' + signedUsd(sumOf(r.agents)) + ' · ohne Full Risk ' +
      signedUsd(sumOf(r.agents.filter(a => a !== full))) + ' (Full Risk: ' + full.trades +
      (full.trades === 1 ? ' Trade)' : ' Trades)'));
  // Daily history (written by the watchdog): distance from the best day, as used by the abort rules (#2105).
  const hist = Array.isArray(r.history) ? r.history.filter(h => h && /^\d{4}-\d{2}-\d{2}$/.test(h.date || '') &&
    h.agents && typeof h.agents === 'object') : [];
  if (hist.length >= 2) {
    const dd = [];
    for (const [key, label] of [['mt-multi-asset', 'MT'], ['d2-donchian', 'D2'], ['aurum', 'Aurum']]) {
      const vals = hist.map(h => [h.date, h.agents[key]]).filter(([, v]) => Number.isFinite(v));
      if (vals.length < 2) continue;
      const peak = vals.reduce((a, b) => (b[1] > a[1] ? b : a));
      const last = vals[vals.length - 1][1];
      dd.push(label + ' ' + signedUsd(last - peak[1]) + ' vom Hoch (' + peak[0].slice(8, 10) + '.' + peak[0].slice(5, 7) + '.)');
    }
    if (dd.length) lines.push('Verlauf seit ' + hist[0].date.slice(8, 10) + '.' + hist[0].date.slice(5, 7) + '.: ' + dd.join(' · '));
  }
  lines.push('Demo-Konto (virtuell), Zuordnung über die Trades jedes Agents, nicht über den gemeinsamen Kontostand');
  const active = r.agents.filter(a => typeof a.status === 'string' && /aktiv|offen/i.test(a.status) && !/pausiert/i.test(a.status));
  const total = active.reduce((sum, a) => sum + a.realizedUsd + a.openUsd, 0);
  const head = active.length
    ? active.length + ' aktiv: ' + active.map(a => a.name.split(' (')[0]).join(', ') + ' · Summe ' + signedUsd(total)
    : 'Keine aktiven Agents · ' + r.agents.length + ' im Ledger';
  // The watchdog refreshes the ledger every morning; older than 36 h means the open results are stale.
  if (now - stamp > 1.5 * DAY) return ['warn', 'Stand veraltet', head, stamp, lines];
  return ['on', 'Aktiv', head, stamp, lines];
}

const pct = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2).replace('.', ',') + ' %';

// Forward tracker for pre-registered candidates D2/D3/D2-OI (issue #2105, forward-tracker.yml, daily).
export function forwardTrackerStatus(r, now = Date.now()) {
  const stamp = Date.parse(r?.asOf);
  if (!Number.isFinite(stamp) || stamp > now + 60000 || !r.variants || typeof r.variants !== 'object') return uncertain;
  const lines = [];
  for (const [key, v] of Object.entries(r.variants)) {
    if (!v || !Number.isInteger(v.closedTrades) || !Number.isFinite(v.avgRealizedPct) || !v.coins || typeof v.coins !== 'object') return uncertain;
    const opened = Object.entries(v.coins).filter(([, c]) => c && c.open);
    if (opened.some(([, x]) => x.open.side !== 'long' && x.open.side !== 'short')) return uncertain;
    const open = opened.map(([c, x]) => c + ' ' + (x.open.side === 'long' ? 'Long' : 'Short'));
    lines.push(key + ' (' + v.label + '): ' + v.closedTrades + ' abgeschl. Trades · Ø realisiert ' + pct(v.avgRealizedPct) +
      ' · offen: ' + (open.length ? open.join(', ') : 'keine'));
  }
  if (!lines.length) return uncertain;
  lines.push('Nur Einstiege ab ' + r.forwardStart + ' · ohne Funding · Bewertung 15.02.2027 · reine Recherche, keine Orders');
  const head = lines[0].split(' · offen')[0];
  if (now - stamp > 3 * DAY) return ['warn', 'Stand veraltet', head, stamp, lines];
  return ['on', 'Aktiv', head, stamp, lines];
}

// Daily read-only watchdog comparing cubrik demo agents with their rules (scheduled task, 05:07 Vienna).
export function watchdogStatus(r, now = Date.now()) {
  const stamp = typeof r?.asOf === 'number' ? r.asOf : Date.parse(r?.asOf);
  if (!Number.isFinite(stamp) || stamp < 1e12 || stamp > now + 60000 || typeof r.ok !== 'boolean' ||
      !Array.isArray(r.alarms) || !Array.isArray(r.positions)) return uncertain;
  const alarms = r.alarms.map(String);
  const positions = r.positions.length;
  // MT positions run without a stop by design; the watchdog writes them with stop null.
  const noStop = r.positions.filter(p => p && p.stop === null).length;
  const posText = noStop ? positions + ' Positionen (' + (positions - noStop) + ' mit Stop, ' + noStop + ' ohne · MT)'
    : positions + ' Positionen mit Stop';
  const lines = [...alarms];
  // Net crypto exposure across all strategies (D2 and MT can be the same bet on falling crypto prices).
  const ex = r.exposure;
  if (ex && Number.isFinite(ex.cryptoNetUsd) && Number.isFinite(ex.cryptoNetPctEquity)) {
    const parts = ex.byAgent && typeof ex.byAgent === 'object' ? Object.entries(ex.byAgent)
      .filter(([k, v]) => typeof k === 'string' && Number.isFinite(v)).map(([k, v]) => k + ' ' + signedUsd(v)) : [];
    lines.push('Krypto netto ' + signedUsd(ex.cryptoNetUsd) + ' (' + pct(ex.cryptoNetPctEquity) + ' vom Konto)' +
      (parts.length ? ' · ' + parts.join(' · ') : ''));
  }
  lines.push(...(Array.isArray(r.notes) ? r.notes.map(String) : []));
  lines.push('Prüft Stops, Märkte, Hebel, Margin-Limits und Signale · meldet nur, ändert nichts');
  if (now - stamp > 2 * DAY) return ['warn', 'Stand veraltet', 'Letzter Wächter-Lauf', stamp, lines];
  if (!r.ok || alarms.length) return ['warn', 'Alarm', alarms.length + ' Alarm(e) · ' + positions + ' Positionen', stamp, lines];
  return ['on', 'OK', 'Keine Alarme · ' + posText, stamp, lines];
}

// Deterministic D2 executor on the OKX EEA demo account (d2-okx-demo.yml, daily 00:23 UTC).
export function okxDemoD2Status(r, now = Date.now()) {
  const stamp = Date.parse(r?.asOf);
  if (r?.id !== 'MERIDIAN-D2-OKX-DEMO' || !Number.isFinite(stamp) || stamp > now + 60000 ||
      !Array.isArray(r.positions) || !Array.isArray(r.actions) || !Array.isArray(r.notes)) return uncertain;
  const errors = Array.isArray(r.errors) ? r.errors.map(String) : [];
  const failed = r.actions.filter(a => a && a.error);
  const pos = r.positions.map(p => String(p.coin) + ' ' + (Number(p.pos) > 0 ? 'Long' : 'Short'));
  // positions are read at the start of the run, before this run's orders.
  const kind = a => a.kind === 'entry' ? (a.body?.side === 'buy' ? 'Long eröffnet' : a.body?.side === 'sell' ? 'Short eröffnet' : 'eröffnet')
    : a.kind === 'exit' ? 'geschlossen' : a.kind === 'kill-close' ? 'per Not-Aus geschlossen' : String(a.kind);
  const sent = r.actions.filter(a => a && a.sent).map(a => String(a.coin) + ' ' + kind(a));
  const before = pos.length ? 'vor dem Lauf ' + pos.length + ' offen: ' + pos.join(', ') : 'vor dem Lauf keine Position';
  const head = sent.length ? 'Heute: ' + sent.join(', ') + ' · ' + before : before;
  const lines = [...errors.map(e => 'Fehler: ' + e), ...failed.map(a => 'Order-Fehler ' + a.coin + ': ' + a.error),
    ...r.notes.map(String), 'Nur OKX-EEA-Demo · gleiche Regeln wie cubrik-D2 · Not-Aus: meridian-kill-switch.yml'];
  if (errors.length || failed.length) return ['warn', 'Fehler', head, stamp, lines];
  if (now - stamp > 26 * 3600000) return ['warn', 'Stand veraltet', head, stamp, lines];
  return ['on', 'Aktiv', head, stamp, lines];
}

// MT slow multi-asset trend, forward only (mtrend_forward.py inside forward-tracker.yml).
export function mtForwardStatus(r, now = Date.now()) {
  const stamp = Date.parse(r?.asOf);
  if (r?.id !== 'MERIDIAN-MT-FORWARD' || !Number.isFinite(stamp) || stamp > now + 60000 ||
      !Number.isFinite(r.returnPct) || !r.weights || typeof r.weights !== 'object') return uncertain;
  const w = Object.entries(r.weights).filter(([, v]) => Number.isFinite(v) && Math.abs(v) >= 0.005)
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  const fmt = v => (v > 0 ? '+' : '−') + Math.abs(v * 100).toFixed(1).replace('.', ',') + ' %';
  const since = /^\d{4}-\d{2}-\d{2}$/.test(r.firstAllocation || '') ?
    r.firstAllocation.slice(8, 10) + '.' + r.firstAllocation.slice(5, 7) + '.' : String(r.firstAllocation);
  const head = 'Rendite ' + pct(r.returnPct) + ' seit ' + since + ' · ' + (r.days || 0) + (r.days === 1 ? ' Tag' : ' Tage');
  const lines = ['Gewichte: ' + (w.length ? w.map(([m, v]) => m + ' ' + fmt(v)).join(', ') : 'keine'),
    'Kosten ' + pct(r.costsPct || 0) + (Number.isFinite(r.sharpe) ? ' · Sharpe ' + String(r.sharpe).replace('.', ',') : ''),
    'Entscheidung am ' + (r.decisionDate || '2027-06-16') + ' · nur Forward-Rechnung, keine Orders'];
  if (now - stamp > 3 * DAY) return ['warn', 'Stand veraltet', head, stamp, lines];
  return ['on', 'Aktiv', head, stamp, lines];
}

// P2 Listing-Short forward paper test (meridian-forward-listing.json, forward tracker, no orders).
export function listingForwardStatus(r, now = Date.now()) {
  const stamp = Date.parse(r?.asOf);
  const s = r?.summary;
  if (r?.id !== 'MERIDIAN-LISTING-SHORT-FORWARD' || !Number.isFinite(stamp) || stamp > now + 60000 || !s ||
      !Number.isFinite(s.listings) || !Number.isFinite(s.realizedPctAccount)) return uncertain;
  const since = /^\d{4}-\d{2}-\d{2}$/.test(r.start || '') ? r.start.slice(8, 10) + '.' + r.start.slice(5, 7) + '.' : '?';
  const head = s.listings ? s.listings + ' Listings · ' + s.closed + ' abgeschlossen · realisiert ' + pct(s.realizedPctAccount) +
    (s.open ? ' · offen ' + pct(s.openPctAccount || 0) : '') : 'seit ' + since + ' noch kein neues Listing';
  const open = (r.trades || []).filter(t => t && t.status === 'open' && typeof t.symbol === 'string')
    .map(t => t.symbol.replace(/USDT$/, '') + ' Tag ' + t.day + ' ' + pct(t.netPctAccount || 0));
  const lines = [];
  if (open.length) lines.push('Offen: ' + open.slice(0, 6).join(', ') + (open.length > 6 ? ' …' : ''));
  if (s.closed) lines.push('Trefferquote ' + String(s.winRate ?? '–').replace('.', ',') + ' % · ausgestoppt ' + s.stopped +
    (s.pf != null ? ' · PF ' + String(s.pf).replace('.', ',') : '') +
    (s.fundingPending ? ' · vorläufig, Funding für ' + s.fundingPending + ' ausstehend' : ''));
  lines.push('Regel: Short Tag 2 nach Listing, Stop +40 %, 30 Tage · nur Papier, keine Orders · Entscheidung 16.06.2027');
  if (now - stamp > 3 * DAY) return ['warn', 'Stand veraltet', head, stamp, lines];
  return ['on', 'Aktiv', head, stamp, lines];
}

// MT demo execution on cubrik vs tracker targets; the watchdog writes watchdog-status.json -> mt.
export function mtExecutionStatus(r, now = Date.now()) {
  const stamp = typeof r?.asOf === 'number' ? r.asOf : Date.parse(r?.asOf);
  const mt = r?.mt;
  if (!Number.isFinite(stamp) || stamp > now + 60000 || !mt || !Array.isArray(mt.rows) || !mt.rows.length ||
      mt.rows.some(x => !x || typeof x.market !== 'string' || !Number.isFinite(x.targetUsd) || !Number.isFinite(x.actualUsd)))
    return ['unknown', 'Noch keine Daten', 'Der Wächter hat noch keinen MT-Abgleich geschrieben', null, []];
  const usd = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(Math.round(v)).toLocaleString('de-AT') + ' USD';
  const off = x => {
    if (Math.abs(x.targetUsd) < 300) return Math.abs(x.actualUsd) > 300;  // below rebalance threshold
    return Math.sign(x.targetUsd) !== Math.sign(x.actualUsd) || Math.abs(x.actualUsd - x.targetUsd) > Math.max(300, 0.3 * Math.abs(x.targetUsd));
  };
  const bad = mt.rows.filter(off);
  const head = (mt.rows.length - bad.length) + '/' + mt.rows.length + ' im Ziel' +
    (bad.length ? ' · abweichend: ' + bad.map(x => x.market).join(', ') : '');
  const lines = [...mt.rows.map(x => x.market + ': Ziel ' + usd(x.targetUsd) + ' · Ist ' + usd(x.actualUsd) + (off(x) ? ' ⚠' : '')),
    'Ziel = Tracker-Gewicht × 20.000 USD · Positionen bewusst ohne Stop · Abgleich durch den Wächter'];
  if (now - stamp > 2 * DAY) return ['warn', 'Stand veraltet', head, stamp, lines];
  if (bad.length) return ['warn', 'Abweichung', head, stamp, lines];
  return ['on', 'Im Ziel', head, stamp, lines];
}

// Shown first in the Laufstatus; every other source is an older paper bot, folded below.
const DEMO_SOURCES = new Set(['OKX-Demo-Executor D2','Listing-Short (Forward-Papier)','MT-Umsetzung · cubrik-Demo vs. Tracker','MT Multi-Asset-Trend (Forward)',
  'Meridian Wächter · cubrik Demo','Forward-Tracker D2 · D3 · D2-OI','cubrik Demo-Agents']);

const sources = [
  ['OKX-Demo-Executor D2',async()=>{
    try {return okxDemoD2Status(await read(raw('okx-demo-d2.json'),true));}
    catch {return okxDemoD2Status(null);}
  }],
  ['MT-Umsetzung · cubrik-Demo vs. Tracker',async()=>{
    try {return mtExecutionStatus(await read(raw('watchdog-status.json'),true));}
    catch {return mtExecutionStatus(null);}
  }],
  ['Listing-Short (Forward-Papier)',async()=>{
    try {return listingForwardStatus(await read(raw('meridian-forward-listing.json'),true));}
    catch {return listingForwardStatus(null);}
  }],
  ['MT Multi-Asset-Trend (Forward)',async()=>{
    try {return mtForwardStatus(await read(raw('meridian-forward-mt.json'),true));}
    catch {return mtForwardStatus(null);}
  }],
  ['Meridian Wächter · cubrik Demo',async()=>{
    try {return watchdogStatus(await read(raw('watchdog-status.json'),true));}
    catch {return watchdogStatus(null);}
  }],
  ['Forward-Tracker D2 · D3 · D2-OI',async()=>{
    try {return forwardTrackerStatus(await read(raw('meridian-forward.json'),true));}
    catch {return forwardTrackerStatus(null);}
  }],
  ['cubrik Demo-Agents',async()=>{
    try {return cubrikDemoStatus(await read(raw('cubrik-demo-ledger.json'),true));}
    catch {return cubrikDemoStatus(null);}
  }],
  ['Funding-Spread V4 · Phase B',async()=>{
    try {return v4StageBStatus(await read(raw('v4-funding-spread-stage-b.json'),true));}
    catch {return v4StageBStatus(null);}
  }],
  [quartileName,async()=>{
    try {return quartileStatus(await read(raw('btc-entry-quartile-forward.json'),true));}
    catch {return quartileStatus(null);}
  }],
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
  let openTarget = location.hash === '#'+quartileAnchor;
  function followTarget() {
    if (!openTarget || view.hidden) return;
    panel.open=true;
    const target=rows.querySelector('#'+quartileAnchor);
    if (!target) return;
    const legacy=target.closest('#paper-status-legacy');
    if (legacy) legacy.open=true;
    const details=target.querySelector('details');
    if (details) details.open=true;
    target.scrollIntoView({block:'center'});
    openTarget=false;
  }
  window.addEventListener('hashchange',()=>{
    openTarget=location.hash==='#'+quartileAnchor;
    followTarget();
  });
  async function refresh(force=false) {
    if (view.hidden || document.hidden || button.disabled || (!force && Date.now()-last<600000)) return;
    button.disabled=true;
    if (force) clearReadCache(); // manual "Status aktualisieren" always fetches fresh
    try {
      const results=await Promise.all(sources.map(async ([name,load])=>{
        try {return [name,await load()];} catch {return [name,uncertain];}
      }));
      const visible = results;
      const order={on:0,warn:1,unknown:2,off:3};
      visible.sort((a,b)=>order[a[1][0]]-order[b[1][0]]);
      const fragment=document.createDocumentFragment();
      const legacyRows=document.createElement('div');
      const legacyOpen=rows.querySelector('#paper-status-legacy')?.open===true;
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
        if(name===quartileName)row.id=quartileAnchor;
        if (lines) {
          const disclosure=document.createElement('details');
          disclosure.dataset.strategy=name;
          disclosure.open=expanded.has(name);
          const summary=document.createElement('summary');
          summary.textContent='Details';
          disclosure.append(summary);
          for (const line of lines) {
            const item=document.createElement('p');
            item.textContent=line;
            disclosure.append(item);
          }
          row.append(disclosure);
        }
        // Older paper bots only appear while they report something (active or a warning);
        // without data or after they ended they are left out instead of piling up as "unklar".
        if (DEMO_SOURCES.has(name)) fragment.append(row);
        else if (tone==='on' || tone==='warn') legacyRows.append(row);
      }
      // Older paper bots: folded below the demo strategies, remembering whether the person opened them.
      if (legacyRows.childElementCount) {
        const legacy=document.createElement('details');
        legacy.id='paper-status-legacy';
        legacy.open=legacyOpen;
        const legacySummary=document.createElement('summary');
        const legacyWarn=visible.filter(([n,st])=>!DEMO_SOURCES.has(n)&&st[0]==='warn').length;
        // Name any warning or unclear row in the folded block, so a header count never points nowhere.
        legacySummary.textContent='Paper-Bots (alt) · '+legacyRows.childElementCount+
          (legacyWarn?' · '+legacyWarn+' prüfen':'');
        if (legacyWarn) legacySummary.dataset.tone='warn';
        legacy.append(legacySummary,legacyRows);
        fragment.append(legacy);
      }
      rows.replaceChildren(fragment);
      followTarget();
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
  new MutationObserver(()=>{followTarget();refresh();}).observe(view,{attributes:true,attributeFilter:['hidden','class']});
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
    panel.open=true;
    card.after(panel);  // Bots: real Pionex bots first, then demo/paper status, then the wallet paper card
    mountPaperStatus(panel);
  }
}

// The push application has its own scope. No fetch handler or cached account data.
self.addEventListener('push', event => {
  let alert;
  try { alert = event.data?.json(); } catch { /* Older pushes can be empty. */ }
  let title = 'Meridian · Risikowarnung';
  let body = 'Bitte prüfe deine Pionex-Positionen in Meridian.';
  if (alert?.type === 'liquidation-risk' && alert.symbol &&
      [alert.distancePct, alert.thresholdPct, alert.markPrice, alert.liquidationPrice].every(Number.isFinite)) {
    const number = value => value.toLocaleString('de-AT', {maximumSignificantDigits: 9});
    title = 'Pionex · ' + alert.symbol + ' ' + alert.direction;
    body = 'Abstand zur Liquidation ' + number(alert.distancePct) + ' % · Warnschwelle < ' +
      number(alert.thresholdPct) + ' %\nMarkpreis ' + number(alert.markPrice) +
      ' · Liquidationskurs ' + number(alert.liquidationPrice);
    if (alert.count > 1) body += ' · Weitere neue Warnungen: ' + (alert.count - 1);
  }
  const gap=alert?.type==='coverage-missing';
  if(gap){
    title='Meridian · Überwachung unvollständig';
    body='Vollständige Abdeckung nicht bestätigt. Bitte die Liquidationsabstände direkt in Pionex prüfen.';
  }
  const stress=alert?.type==='lite-stress';
  if(stress){
    title='Futures Lite · Modellwarnung';
    body=(alert.assumed?'Annahme: PnL in BTC. ':'')+'Bei 10 % Gegenbewegung könnte der Einsatz aufgebraucht sein. Liquidationspreis in Pionex prüfen.';
  }
  const lite=alert?.type==='lite-change';
  if(lite){
    title='Futures Lite · '+(alert.kind==='margin'?'Dynamische Margin':'Einsatz')+' geändert';
    body='Liquidationsabstand unbestätigt. Bitte direkt in Pionex prüfen.';
  }
  const comparison=alert?.type==='manual-reference';
  if(comparison){
    title='Meridian · Manueller Preisvergleich';
    body=alert.symbol+' '+alert.direction+' · USDT-M statt COIN-M · '+
      (alert.expiresAt>Date.now()?'unter 10 % Abstand zur manuellen Referenz.':'Referenz abgelaufen.')+
      ' Liquidationspreis in Pionex prüfen.';
  }
  event.waitUntil(self.registration.showNotification(title, {
    body,
    icon: '../../icon-192.png',
    tag: stress?'meridian-stress':lite?'meridian-lite':gap?'meridian-coverage':comparison?'meridian-reference':'meridian-liquidation-risk'
  }));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow(new URL('../', self.registration.scope).href));
});

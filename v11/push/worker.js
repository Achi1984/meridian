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
  event.waitUntil(self.registration.showNotification(title, {
    body,
    icon: '../../icon-192.png',
    tag: 'meridian-liquidation-risk'
  }));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow(new URL('../', self.registration.scope).href));
});

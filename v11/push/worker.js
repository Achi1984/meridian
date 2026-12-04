// The push application has its own scope. No fetch handler or cached account data.
self.addEventListener('push', event => {
  event.waitUntil(self.registration.showNotification('Meridian · Risikowarnung', {
    body: 'Bitte prüfe deine Pionex-Positionen in Meridian.',
    icon: '../../icon-192.png',
    tag: 'meridian-liquidation-risk'
  }));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow(new URL('../', self.registration.scope).href));
});

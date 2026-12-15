const API = 'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/liquidation-push/';

export async function requestPush(access, route, body, fetchImpl = globalThis.fetch) {
  const credential = access.getToken();
  if (!credential) throw new Error('Zugang gesperrt. Bitte erneut entsperren.');
  const headers = {authorization: 'Bearer ' + credential, accept: 'application/json'};
  if (body) headers['content-type'] = 'application/json';
  const response = await fetchImpl(API + route, {
    method: body ? 'POST' : 'GET', headers, body: body && JSON.stringify(body),
    cache: 'no-store', credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer',
    signal: AbortSignal.timeout(15000)
  });
  if (!response.ok) throw new Error('Meridian konnte die Gerätefreigabe nicht bestätigen.');
  if (route === 'key') return response.json();
}

function vapidKey(value) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9_-]{87}$/.test(value)) {
    throw new Error('Der Benachrichtigungsschlüssel ist ungültig.');
  }
  return Uint8Array.from(atob(value.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
}

export async function enablePush({access, notifications, workers, request = requestPush}) {
  // iOS requires the permission prompt in the original click handler's activation.
  const permission = await notifications.requestPermission();
  if (permission !== 'granted') throw new Error('Push-Freigabe fehlt. Prüfe die Mitteilungseinstellungen dieses Geräts.');
  const {publicKey} = await request(access, 'key');
  const applicationServerKey = vapidKey(publicKey);
  const registered = await workers.register('./worker.js', {scope: './'});
  const registration = await workers.ready;
  if (registration.scope !== registered.scope) throw new Error('Push-Modul wird aktualisiert. Bitte erneut versuchen.');
  const previous = await registration.pushManager.getSubscription();
  const subscription = previous || await registration.pushManager.subscribe({userVisibleOnly: true, applicationServerKey});
  try {
    await request(access, 'subscribe', subscription.toJSON());
  } catch (error) {
    if (!previous) await subscription.unsubscribe().catch(() => {});
    throw error;
  }
}

export async function disablePush({access, workers, scope = new URL('./', import.meta.url).href, request = requestPush}) {
  const registration = await workers.getRegistration('./');
  if (!registration || registration.scope !== scope) return;
  const subscription = await registration.pushManager.getSubscription();
  if (!subscription) return;
  await request(access, 'unsubscribe', {endpoint: subscription.endpoint});
  if (!await subscription.unsubscribe()) throw new Error('Meridian hat das Gerät abgemeldet. Bitte prüfe die lokale Push-Freigabe.');
}

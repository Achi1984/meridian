import test from 'node:test';
import assert from 'node:assert/strict';
import {disablePush, enablePush, requestPush} from '../v11/push/subscription.js';

function device(existing = false) {
  const calls = [];
  let local = existing;
  const subscription = {endpoint: 'https://push.example/device',
    toJSON: () => ({endpoint: 'https://push.example/device', keys: {auth: 'device-key'}}),
    unsubscribe: async () => { local = false; return true; }};
  const scope = 'https://site.test/meridian/v11/push/';
  const registration = {scope, pushManager: {
    getSubscription: async () => local ? subscription : null,
    subscribe: async options => {
      assert.equal(options.userVisibleOnly, true);
      assert.equal(options.applicationServerKey.length, 65);
      local = true; return subscription;
    }
  }};
  const request = async (_access, route, body) => {
    calls.push([route, body]);
    if (route === 'key') return {publicKey: Buffer.alloc(65, 4).toString('base64url')};
  };
  return {calls, local: () => local, context: {scope, access: {}, request,
    notifications: {requestPermission: async () => 'granted'},
    workers: {register: async () => registration, ready: Promise.resolve(registration), getRegistration: async () => registration}
  }};
}
test('device confirmation requires successful authenticated server registration and can be reversed', async () => {
  const {context, calls, local} = device();
  await enablePush(context);
  assert.equal(local(), true);
  assert.deepEqual(calls.map(c => c[0]), ['key','subscribe']);
  await disablePush(context);
  assert.equal(local(), false);
  assert.deepEqual(calls.at(-1), ['unsubscribe', {endpoint: 'https://push.example/device'}]);
});
test('failed registration rolls back a new local subscription and preserves an existing one for retry', async () => {
  for (const existing of [false, true]) {
    const {context, local} = device(existing);
    const request = context.request;
    context.request = (access, route, body) => {
      if (route === 'subscribe') throw Error('failed');
      return request(access, route, body);
    };
    await assert.rejects(enablePush(context));
    assert.equal(local(), existing);
  }
});
test('denied permission makes no API call; failed server opt-out remains retryable', async () => {
  const {context, calls, local} = device(true);
  context.notifications.requestPermission = async () => 'denied';
  await assert.rejects(enablePush(context));
  assert.equal(calls.length, 0);
  context.request = async () => { throw Error('offline'); };
  await assert.rejects(disablePush(context));
  assert.equal(local(), true);
});
test('locked access sends no request; authentication is confined to the fixed gateway', async () => {
  await assert.rejects(requestPush({getToken: () => null}, 'key', null, () => assert.fail('network')));
  const result = await requestPush({getToken: () => 'test-only'}, 'key', undefined, async (url, opts) => {
    assert.equal(new URL(url).pathname, '/api/private/liquidation-push/key');
    assert.equal(opts.headers.authorization, 'Bearer test-only');
    assert.equal(opts.redirect, 'error');
    assert.equal(opts.cache, 'no-store');
    return Response.json({publicKey:'key'});
  });
  assert.equal(result.publicKey, 'key');
});
test('push shows risk details, handles legacy payloads and opens the fixed dashboard', async () => {
  const {readFile} = await import('node:fs/promises');
  const {runInNewContext} = await import('node:vm');
  const events = new Map(), notifications = [], windows = [];
  const scope = 'https://site.test/meridian/v11/push/';
  const self = {
    registration: {scope, showNotification: (...args) => {notifications.push(args); return Promise.resolve();}},
    clients: {openWindow: async url => windows.push(url)},
    addEventListener: (type, handler) => events.set(type, handler)
  };
  runInNewContext(await readFile(new URL('../v11/push/worker.js', import.meta.url), 'utf8'), {self, URL});
  let pending;
  events.get('push')({data: {json: () => ({symbol: 'private-symbol', price: 9999})}, waitUntil: p => {pending = p;}});
  await pending;
  assert.equal(notifications.length, 1);
  assert.doesNotMatch(JSON.stringify(notifications), /private-symbol|9999/);
  const risk = {type: 'liquidation-risk', symbol: 'ETH_USDT', direction: 'SHORT',
    markPrice: 100, liquidationPrice: 108, distancePct: 8, thresholdPct: 10, count: 2};
  events.get('push')({data: {json: () => risk}, waitUntil: p => {pending = p;}});
  await pending;
  assert.equal(notifications[1][0], 'Pionex · ETH_USDT SHORT');
  assert.match(notifications[1][1].body, /Liquidation 8 % · Warnschwelle < 10 %/);
  assert.match(notifications[1][1].body, /Markpreis 100 · Liquidationskurs 108/);
  assert.match(notifications[1][1].body, /Weitere neue Warnungen: 1/);
  let closed = false;
  events.get('notificationclick')({notification: {close: () => {closed = true;}}, waitUntil: p => {pending = p;}});
  await pending;
  assert.equal(closed, true);
  assert.deepEqual(windows, ['https://site.test/meridian/v11/']);
  assert.deepEqual([...events.keys()].sort(), ['notificationclick', 'push']);
});

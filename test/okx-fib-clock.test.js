import test from 'node:test';
import assert from 'node:assert/strict';
import {createFibClock} from '../okx-fib-clock.mjs';

test('only dispatches fresh closed quarters and coordinates gateway replicas', async () => {
  let time = 900_000;
  let last = 0;
  let calls = 0;
  const db = {async query(sql, [slot]) {
    const won = slot > last;
    last = Math.max(slot, last);
    return {rowCount: Number(won)};
  }};
  const options = {db, token: 'test', now: () => time, request: async (url, init) => {
    assert.ok(url.endsWith('/workflows/okx-fib-demo.yml/dispatches'));
    assert.deepEqual(JSON.parse(init.body), {ref: 'main'});
    calls++;
    return {ok:true};
  }};
  const a = createFibClock(options);
  await a.tick();
  assert.equal(calls, 0);
  time += 45_000;
  await Promise.all([a.tick(), a.tick(), createFibClock(options).tick()]);
  assert.equal(a.status.state, 'accepted');
  assert.equal(calls, 1);
  time += 1_200_000;
  await a.tick();
  assert.equal(calls, 1);
});

test('retries database outage but consumes slot on ambiguous dispatch', async () => {
  let claims = 0;
  let attempts = 0;
  const clock = createFibClock({now: () => 945_000, token:'test',
    db:{async query() { if (++claims === 1) throw Error(); return {rowCount:1}; }},
    request:async () => { attempts++; throw Error(); }});
  await clock.tick();
  assert.equal(clock.status.state, 'database_unavailable');
  await clock.tick();
  await clock.tick();
  assert.equal(clock.status.state, 'dispatch_unconfirmed');
  assert.equal(attempts, 1);
});

test('companion fallback respects UTC offsets, existing runs and separate claims', async () => {
  const {companionSchedules} = await import('../okx-fib-clock.mjs');
  for (const schedule of companionSchedules) {
    let time = schedule.period + schedule.offset;
    let runs = [{status:'completed', conclusion:'success', event:'schedule', head_branch:'main'}];
    const posted = [];
    const clock = createFibClock({schedule, token:'test', now:() => time,
      db:{async query(sql, [slot,key]) {
        assert.equal(key,'strategy_clock_' + schedule.workflow);
        assert.equal(slot, time - 45_000);
        return {rowCount:1};
      }},
      request:async (url, options) => {
        if (options.method === 'POST') posted.push(String(url));
        return {ok:true,json:async () => ({workflow_runs:runs})};
      }});
    await clock.tick();
    assert.equal(clock.status.state, 'waiting');
    time += 45_000;
    await clock.tick();
    assert.equal(clock.status.state, 'run_observed');
    runs = [];
    time += schedule.period;
    await clock.tick();
    await clock.tick();
    assert.equal(posted.length, 1);
    assert.ok(posted[0].endsWith('/' + schedule.workflow + '.yml/dispatches'));
  }
});


test('spot discovery fallback ignores PR diagnostics and binds the publication slot', async () => {
  const {companionSchedules} = await import('../okx-fib-clock.mjs');
  const schedule = companionSchedules.find(item => item.workflow === 'spot-discovery');
  assert.equal(schedule.period, 300_000);
  assert.equal(schedule.offset, 0);
  const claims = [];
  const posts = [];
  const clock = createFibClock({schedule, token:'test', now: () => 645_000,
    db:{async query(sql, values) { claims.push(values); return {rowCount:1}; }},
    request:async (url, options) => {
      if (options.method === 'POST') posts.push(JSON.parse(options.body));
      return {ok:true, json:async () => ({workflow_runs:[
        {event:'pull_request', head_branch:'main', status:'completed', conclusion:'success'},
        {event:'workflow_dispatch', head_branch:'feature', status:'queued'}]})};
    }});
  await clock.tick();
  await clock.tick();
  assert.deepEqual(claims, [[600_000, 'strategy_clock_spot-discovery']]);
  assert.deepEqual(posts, [{ref:'main', inputs:{slot_ms:'600000'}}]);
});

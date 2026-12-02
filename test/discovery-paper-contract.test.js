import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {validate} from '../test-support/emerging-spot-paper-v1-validator.mjs';

const pinned = 'ccba49a0bd231f6be474bdef6279e482a719ad1a';
const fixture = JSON.parse(readFileSync(new URL('./fixtures/discovery-paper-contract-v1.json', import.meta.url)));
const consumer = () => structuredClone(fixture.syntheticConsumerOnly);

test('versioned producer fixture is produced by discovery with original detection and later quote', () => {
  const result = spawnSync('python3', ['-B', 'test-support/discovery-contract-producer.py'], {encoding: 'utf8'});
  assert.equal(result.status, 0, result.stderr || result.error?.message);
  assert.equal(fixture.schemaVersion, 1);
  assert.deepEqual(JSON.parse(result.stdout), fixture.producer);
  const {initial, later} = fixture.producer;
  assert.equal(initial.market, null);
  assert.equal(initial.quote, null);
  for (const key of ['eventId', 'id', 'rank', 'detectedAt', 'firstObservedAt', 'rankObservedAt', 'detectionCriteria']) {
    assert.deepEqual(later[key], initial[key]);
  }
  assert.ok(Date.parse(later.quoteAt) > Date.parse(initial.detectedAt));
  assert.equal(later.quote.currency, 'USDT');
});

test('consumer schema accepts only its bounded synthetic shape, not discovery events', () => {
  // This is a hypothetical fixture conversion, not a production feed adapter.
  const {signal, independentlyEstablishedCohort, bookAt, book} = fixture.syntheticAdapterInput;
  assert.equal(signal.market.quote, 'USD');
  assert.equal(book.market, signal.market.symbol);
  assert.equal(bookAt, signal.detectedAt);
  const at = Date.parse(signal.detectedAt);
  const hypothetical = {schema: 'EMERGING_SPOT_PAPER_FIXTURE_V1', source: 'synthetic-fixture',
    events: [{at, signals: [{asset: signal.id, market: signal.market.symbol,
      cohort: independentlyEstablishedCohort, rank: signal.rank, firstSignalAt: at}], quotes: [book]}]};
  assert.deepEqual(hypothetical, consumer());
  assert.doesNotThrow(() => validate(consumer()));
  const input = consumer();
  input.events[0].signals = [fixture.producer.initial];
  assert.throws(() => validate(input), /Invalid first signal/);

  const consumerSignal = consumer().events[0].signals[0];
  for (const change of [{market: null}, {cohort: 'unknown'}, {firstSignalAt: consumerSignal.firstSignalAt - 1},
    {eventId: fixture.producer.initial.eventId}]) {
    input.events[0].signals = [{...consumerSignal, ...change}];
    assert.throws(() => validate(input), /Invalid first signal/);
  }
  input.events[0].signals = [consumerSignal];
  input.events[0].quotes[0].quoteAt = fixture.producer.later.quoteAt;
  assert.throws(() => validate(input), /Duplicate or invalid market/);
});

test('actual pinned consumer validates the synthetic control and exposes replay limitations',
  {skip: process.env.VERIFY_PINNED_CONSUMER !== '1' && 'Set VERIFY_PINNED_CONSUMER=1 and fetch the pinned commit'}, async () => {
    const source = execFileSync('git', ['show', `${pinned}:scripts/emerging-spot-paper/engine.mjs`], {encoding: 'utf8'});
    const {replay} = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
    const valid = consumer();
    assert.equal(replay(valid).entries.length, 1);
    const raw = consumer();
    raw.events[0].signals = [fixture.producer.initial];
    assert.throws(() => replay(raw), /Invalid first signal/);

    const retry = consumer();
    const first = retry.events[0];
    first.quotes = [];
    retry.events.push({at: first.at + 60_000,
      signals: [{...first.signals[0], firstSignalAt: first.at + 60_000}],
      quotes: consumer().events[0].quotes});
    const result = replay(retry);
    assert.equal(result.entries.length, 0);
    assert.ok(result.journal.some(item => item.type === 'entry_rejected' && item.reason === 'missing_full_size_ask'));
    assert.ok(result.journal.some(item => item.type === 'duplicate_signal'));
  });

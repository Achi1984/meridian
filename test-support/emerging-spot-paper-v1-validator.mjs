// Extracted from #1877 engine.mjs at ccba49a0bd231f6be474bdef6279e482a719ad1a.
// This validates fixture shape only; it is not the consumer replay or an adapter.
const CONTRACT = 'EMERGING_SPOT_PAPER_FIXTURE_V1';
const DAY = 86_400_000;
const finitePositive = n => Number.isFinite(n) && n >= 1e-8 && n <= 1e12;
const hasOnly = (value, keys) => Object.keys(value).every(key => keys.includes(key));

function assert(ok, message) {
  if (!ok) throw new Error(message);
}

export function validate(input) {
  assert(input?.schema === CONTRACT && input.source === 'synthetic-fixture',
    'Only the provisional synthetic fixture contract is supported');
  assert(hasOnly(input, ['schema', 'source', 'events']), 'Invalid input fields');
  assert(Array.isArray(input.events) && input.events.length > 0, 'Events required');
  let previous = -Infinity;
  const marketAssets = new Map();
  for (const event of input.events) {
    assert(event && hasOnly(event, ['at', 'signals', 'quotes']) &&
      Number.isSafeInteger(event.at) && event.at >= 0 &&
      event.at <= 8_640_000_000_000_000 - 90 * DAY && event.at > previous,
    'Events must be strictly chronological milliseconds');
    previous = event.at;
    assert(Array.isArray(event.signals) && Array.isArray(event.quotes), 'Signals and quotes required');
    const markets = new Set();
    for (const q of event.quotes) {
      assert(q && hasOnly(q, ['market', 'status', 'bid', 'ask', 'bidSize', 'askSize']) &&
        typeof q.market === 'string' && q.market.length > 0 && !markets.has(q.market), 'Duplicate or invalid market');
      markets.add(q.market);
      assert(['active', 'delisted', 'illiquid'].includes(q.status), 'Invalid market status');
      for (const field of ['bid', 'ask', 'bidSize', 'askSize']) {
        assert(q[field] === null || finitePositive(q[field]), `Invalid ${field}`);
      }
      assert(q.bid === null || q.ask === null || q.bid <= q.ask, 'Crossed quote');
    }
    for (const s of event.signals) {
      assert(s && hasOnly(s, ['asset', 'market', 'cohort', 'rank', 'firstSignalAt']) &&
        typeof s.asset === 'string' && s.asset.length > 0 &&
        typeof s.market === 'string' && s.market.length > 0 &&
        s.market !== 'BTC-USD' &&
        ['recent_issue', 'older_breakout'].includes(s.cohort) &&
        Number.isInteger(s.rank) && s.rank >= 1 && s.rank <= 1000 &&
        s.firstSignalAt === event.at, 'Invalid first signal');
      assert(!marketAssets.has(s.market) || marketAssets.get(s.market) === s.asset,
        'Market identity must map to one asset');
      marketAssets.set(s.market, s.asset);
    }
  }
}

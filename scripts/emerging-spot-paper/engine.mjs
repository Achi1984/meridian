export const CONTRACT = 'EMERGING_SPOT_PAPER_FIXTURE_V1';
const DAY = 86_400_000;
const INITIAL = 1000;
const BUDGET = 100;
const CAP = 500;
const FEE = 0.001;
const IMPACT = 0.001;
const MAX_AGE = DAY;
const policies = ['hold7', 'hold30', 'hold90', 'trend'];
const horizons = {hold7: 7, hold30: 30, hold90: 90};
const finitePositive = n => Number.isFinite(n) && n >= 1e-8 && n <= 1e12;
const hasOnly = (value, keys) => Object.keys(value).every(key => keys.includes(key));

function assert(ok, message) {
  if (!ok) throw new Error(message);
}

function validate(input) {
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
      assert(q && hasOnly(q, ['market', 'status', 'bid', 'ask', 'bidSize', 'askSize', 'sourceTime']) &&
        typeof q.market === 'string' && q.market.length > 0 && !markets.has(q.market), 'Duplicate or invalid market');
      markets.add(q.market);
      assert(q.sourceTime === undefined || q.sourceTime === event.at, 'Quote timestamp must match its snapshot');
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

const buy = (budget, ask) => {
  const quantity = budget / (ask * (1 + IMPACT) * (1 + FEE));
  return {quantity, cost: budget, raw: quantity * ask};
};
const sale = (quantity, bid) => {
  const raw = quantity * bid;
  return {raw, proceeds: raw * (1 - IMPACT) * (1 - FEE)};
};
const round = value => value === null ? null : Math.round(value * 1e8) / 1e8;
const arm = () => ({cash: INITIAL, grossCash: INITIAL, positions: [], closed: [], peak: INITIAL, maxDrawdown: 0, valuationGaps: 0});

function quoteProblem(q, quantity) {
  if (!q) return 'missing_quote';
  if (q.status === 'delisted') return 'delisted';
  if (q.status === 'illiquid') return 'illiquid';
  if (q.bid === null) return 'missing_bid';
  if (q.bidSize === null || q.bidSize < quantity) return 'illiquid';
  return null;
}

function mark(account, at) {
  let gross = account.grossCash;
  let net = account.cash;
  const holdings = [];
  for (const p of account.positions) {
    const reason = p.problem || (!p.lastBid ? 'missing_bid' :
      at - p.lastBid.at > MAX_AGE ? 'stale_valuation' : null);
    holdings.push({asset: p.asset, market: p.market, cohort: p.cohort,
      enteredAt: p.enteredAt, quantity: round(p.quantity), status: reason || 'valued',
      lastBidAt: p.lastBid?.at ?? null,
      valuationType: reason ? 'unavailable' : p.lastBid.at === at ? 'current_quote' : 'indicative_cached'});
    if (reason) return {gross: null, net: null, holdings: account.positions.map(x => ({
      asset: x.asset, market: x.market, cohort: x.cohort, enteredAt: x.enteredAt,
      quantity: round(x.quantity), status: x.problem || (!x.lastBid ? 'missing_bid' :
        at - x.lastBid.at > MAX_AGE ? 'stale_valuation' : 'valued'),
      lastBidAt: x.lastBid?.at ?? null,
      valuationType: x.problem || !x.lastBid || at - x.lastBid.at > MAX_AGE
        ? 'unavailable' : x.lastBid.at === at ? 'current_quote' : 'indicative_cached'
    }))};
    const value = sale(p.quantity, p.lastBid.bid);
    gross += value.raw;
    net += value.proceeds;
  }
  return {gross, net, holdings};
}

function updateDrawdown(account, at) {
  const value = mark(account, at).net;
  if (value === null) {
    account.valuationGaps++;
    return;
  }
  account.peak = Math.max(account.peak, value);
  account.maxDrawdown = Math.max(account.maxDrawdown, (account.peak - value) / account.peak);
}

function summary(account, at, entries, policy) {
  const m = mark(account, at);
  const closed = account.closed;
  const winner = closed.length ? closed.reduce((a, b) => a.netPnl >= b.netPnl ? a : b) : null;
  const positive = closed.reduce((sum, p) => sum + Math.max(0, p.netPnl), 0);
  const realizedNetPnl = closed.reduce((sum, p) => sum + p.netPnl, 0);
  const realizedEntryCost = closed.reduce((sum, p) => sum + p.entryCost, 0);
  const maturityDays = horizons[policy] ?? 7;
  return {
    cash: round(account.cash), grossEquity: round(m.gross), netEquity: round(m.net),
    grossReturn: m.gross === null ? null : round((m.gross - INITIAL) / INITIAL),
    netReturn: m.net === null ? null : round((m.net - INITIAL) / INITIAL),
    maturePairedCount: entries.filter(e => at >= e.enteredAt + maturityDays * DAY).length,
    realizedNetProceeds: round(closed.reduce((sum, p) => sum + p.netProceeds, 0)),
    realizedNetReturn: realizedEntryCost ? round(realizedNetPnl / realizedEntryCost) : null,
    openPositions: m.holdings,
    unpricedCases: m.holdings.filter(p => p.status !== 'valued'),
    sampledMaxDrawdown: round(account.maxDrawdown),
    drawdownCoverage: account.valuationGaps ? 'partial' : 'complete_at_observations',
    valuationGaps: account.valuationGaps, holdings: m.holdings, closed,
    pendingExits: account.positions.filter(p => p.pendingExit).map(p => ({...p.pendingExit})),
    bestClosed: winner, netExcludingBest: closed.length >= 2
      ? round(closed.reduce((sum, p) => sum + p.netPnl, 0) - winner.netPnl) : null,
    bestWinnerShareOfPositivePnl: positive > 0 ? round(Math.max(0, winner.netPnl) / positive) : null,
    cohorts: Object.fromEntries(['recent_issue', 'older_breakout'].map(cohort => [cohort, {
      entries: entries.filter(e => e.cohort === cohort).length,
      closed: closed.filter(e => e.cohort === cohort).length
    }]))
  };
}

export function replay(input) {
  validate(input);
  const accounts = Object.fromEntries(policies.map(p => [p, arm()]));
  const btc = arm();
  const seen = new Set();
  const entries = [];
  const journal = [];
  let btcAttempted = false;
  for (const event of input.events) {
    const quotes = new Map(event.quotes.map(q => [q.market, q]));
    for (const [policy, account] of Object.entries({...accounts, btc})) {
      for (const p of [...account.positions]) {
        const q = quotes.get(p.market);
        const dueAt = horizons[policy] ? p.enteredAt + horizons[policy] * DAY : null;
        const mature = dueAt !== null && event.at >= dueAt;
        const executionProblem = quoteProblem(q, p.quantity);
        const problem = !q && p.lastBid && event.at - p.lastBid.at > MAX_AGE
          ? 'stale_valuation' : executionProblem;
        if (q || !p.lastBid || event.at - p.lastBid.at > MAX_AGE) {
          p.problem = problem;
        }
        if (problem) {
          if (q || !p.lastBid || event.at - p.lastBid.at > MAX_AGE)
            journal.push({type: 'observation_issue', at: event.at, policy, asset: p.asset, reason: problem});
          if (mature) {
            if (problem !== executionProblem || (!q && p.lastBid && event.at - p.lastBid.at <= MAX_AGE))
              journal.push({type: 'observation_issue', at: event.at, policy, asset: p.asset, reason: executionProblem});
            const first = !p.pendingExit;
            p.pendingExit = {
              asset: p.asset, market: p.market, enteredAt: p.enteredAt, dueAt,
              firstObservedAt: p.pendingExit?.firstObservedAt ?? event.at,
              reason: executionProblem, lastObservedAt: event.at
            };
            journal.push({type: first ? 'pending_exit' : 'pending_exit_update',
              at: event.at, policy, ...p.pendingExit});
          }
          continue;
        }
        p.problem = null;
        p.lastBid = {at: event.at, bid: q.bid};
        p.peakBid = Math.max(p.peakBid, q.bid);
        const trendExit = policy === 'trend' && event.at >= p.enteredAt + 7 * DAY && q.bid <= p.peakBid * 0.8;
        if (mature || trendExit) {
          const value = sale(p.quantity, q.bid);
          const record = {asset: p.asset, cohort: p.cohort, enteredAt: p.enteredAt,
            exitedAt: event.at, grossPnl: round(value.raw - p.rawEntry),
            netPnl: round(value.proceeds - p.cost), entryCost: p.cost,
            grossProceeds: round(value.raw), netProceeds: round(value.proceeds)};
          account.cash += value.proceeds;
          account.grossCash += value.raw;
          account.positions.splice(account.positions.indexOf(p), 1);
          account.closed.push(record);
          journal.push({type: 'exit', at: event.at, policy, ...record, bid: q.bid, quantity: p.quantity});
          if (p.pendingExit) {
            journal.push({type: 'pending_exit_resolved', at: event.at, policy, ...p.pendingExit,
              resolvedAt: event.at, fill: {...record, bid: q.bid, quantity: p.quantity,
                grossProceeds: value.raw, netProceeds: value.proceeds}});
          }
        }
      }
    }
    if (!btcAttempted) {
      btcAttempted = true;
      const q = quotes.get('BTC-USD');
      if (q?.status === 'active' && q.ask !== null && q.askSize !== null) {
        const purchase = buy(INITIAL, q.ask);
        if (q.askSize >= purchase.quantity) {
          btc.cash -= purchase.cost;
          btc.grossCash -= purchase.raw;
          btc.positions.push({asset: 'BTC', market: 'BTC-USD', cohort: 'benchmark',
            enteredAt: event.at, ...purchase, rawEntry: purchase.raw, peakBid: 0, lastBid: null, problem: null});
          const problem = quoteProblem(q, purchase.quantity);
          if (!problem) btc.positions[0].lastBid = {at: event.at, bid: q.bid};
          else btc.positions[0].problem = problem;
          journal.push({type: 'benchmark_entry', at: event.at, market: 'BTC-USD', ...purchase, ask: q.ask});
        }
      }
      if (!btc.positions.length) journal.push({type: 'benchmark_unavailable', at: event.at, reason: 'missing_full_size_ask'});
    }
    for (const s of event.signals) {
      if (seen.has(s.asset)) {
        journal.push({type: 'duplicate_signal', at: event.at, asset: s.asset});
        continue;
      }
      seen.add(s.asset);
      const q = quotes.get(s.market);
      const purchase = q?.ask ? buy(BUDGET, q.ask) : null;
      let reason = null;
      if (!q || q.status !== 'active' || !purchase || q.askSize === null || q.askSize < purchase.quantity)
        reason = 'missing_full_size_ask';
      else if (quoteProblem(q, purchase.quantity)) reason = quoteProblem(q, purchase.quantity);
      else if (policies.some(policy => accounts[policy].cash + 1e-9 < BUDGET ||
        accounts[policy].positions.reduce((sum, p) => sum + p.cost, 0) + BUDGET > CAP + 1e-9))
        reason = 'paired_cash_or_exposure_limit';
      if (reason) {
        journal.push({type: 'entry_rejected', at: event.at, ...s, reason});
        continue;
      }
      entries.push({...s, enteredAt: event.at});
      for (const policy of policies) {
        const account = accounts[policy];
        account.cash -= purchase.cost;
        account.grossCash -= purchase.raw;
        account.positions.push({...s, enteredAt: event.at, ...purchase, rawEntry: purchase.raw,
          lastBid: {at: event.at, bid: q.bid}, peakBid: q.bid, problem: null});
      }
      journal.push({type: 'paired_entry', at: event.at, ...s, ...purchase, ask: q.ask, bid: q.bid});
    }
    for (const account of [...Object.values(accounts), btc]) updateDrawdown(account, event.at);
  }
  const at = input.events.at(-1).at;
  const excludedEvents = journal.filter(row => row.type === 'entry_rejected' || row.type === 'duplicate_signal')
    .map(row => ({at: row.at, asset: row.asset, type: row.type,
      reason: row.reason ?? 'duplicate_signal'}));
  const historicalEvidence = {
    status: 'insufficient_evidence',
    reason: 'synthetic_fixture_is_not_a_point_in_time_historical_archive',
    reportedSnapshot: {
      source: 'issue_description',
      localArchiveAvailable: false,
      emergingBandAssets: 899,
      excludedFor: 'insufficient_history',
      forwardPaperEntries: 0
    },
    horizons: Object.fromEntries([7, 30, 90].map(days => [days, {
      status: 'insufficient_evidence', reason: 'no_historical_snapshot_and_depth_archive'
    }]))
  };
  const comparisons = Object.fromEntries(Object.keys(horizons).map(policy => {
    const trend = new Map(accounts.trend.closed.map(p => [p.asset, p]));
    const pairs = accounts[policy].closed.filter(p => trend.has(p.asset)).map(p => ({
      asset: p.asset, cohort: p.cohort, fixedExitedAt: p.exitedAt,
      trendExitedAt: trend.get(p.asset).exitedAt,
      trendMinusFixedSeconds: (trend.get(p.asset).exitedAt - p.exitedAt) / 1000,
      fixedNetPnl: p.netPnl, trendNetPnl: trend.get(p.asset).netPnl
    }));
    return [policy, pairs];
  }));
  return {
    schema: CONTRACT, source: 'synthetic-fixture', asOf: at, journal, entries,
    historicalEvidence, excludedEvents,
    costAssumptions: {model: 'synthetic_fixture', quoteBasis: 'gross_bid_ask_not_venue_net',
      feeRatePerSide: FEE, adverseImpactRatePerSide: IMPACT},
    maturity: Object.fromEntries([7, 30, 90].map(days => [days, {
      entered: entries.length, matured: entries.filter(e => at >= e.enteredAt + days * DAY).length,
      closed: accounts[`hold${days}`].closed.length
    }])),
    arms: Object.fromEntries(policies.map(p => [p, summary(accounts[p], at, entries, p)])),
    benchmarks: {cash: {netEquity: INITIAL, netReturn: 0},
      btc: btcAttempted && !btc.positions.length ? {status: 'unavailable'} : summary(btc, at, [])},
    matchedClosedComparisons: comparisons
  };
}

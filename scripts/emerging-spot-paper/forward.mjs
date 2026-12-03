import {createHash} from "node:crypto";

export const FORWARD_SCHEMA = "EMERGING_SPOT_PAPER_FORWARD_V2";
const LEGACY_FORWARD_SCHEMA = "EMERGING_SPOT_PAPER_FORWARD_V1";
export const SETTLEMENT_CURRENCY = "USDC";
export const COST_POLICY = Object.freeze({
  id: "EMERGING_SPOT_MODELED_TAKER_FEE_V1",
  version: 1,
  feeBpsPerSide: 20,
  status: "modeled_unverified",
  venueComparison: "separate_verified_comparison_required"
});

const DAY = 86_400_000;
const INITIAL_CASH = 1_000;
const ENTRY_BUDGET = 100;
const EXPOSURE_CAP = 500;
export const MAX_QUOTE_AGE_MS = 15_000;
const MAX_QUOTE_AGE = MAX_QUOTE_AGE_MS;
const FEE = COST_POLICY.feeBpsPerSide / 10_000;
const POLICIES = ["hold7", "hold30", "hold90", "trend"];
const HORIZONS = {hold7: 7, hold30: 30, hold90: 90};
const EVENT_ID = /^discovery-[a-f0-9]{64}$/;
const isRecord = value => value !== null && typeof value === "object" && !Array.isArray(value);
const finitePositive = value => Number.isFinite(value) && value > 0;
const isoMs = value => {
  const time = typeof value === "string" ? Date.parse(value) : NaN;
  return Number.isSafeInteger(time) && time >= 0 ? time : null;
};
const digest = value => createHash("sha256").update(JSON.stringify(value)).digest("hex");
const stable = value => {
  if (Array.isArray(value)) return value.map(stable);
  if (!isRecord(value)) return value;
  return Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])]));
};
const fingerprint = value => digest(stable(value));
const fail = code => { throw new Error(code); };

function assert(ok, code) {
  if (!ok) fail(code);
}

function detectionMetadata(event) {
  return Object.fromEntries([
    "version", "eventId", "id", "type", "rank", "band", "detectedAt",
    "firstObservedAt", "assetFirstObservedAt", "rankObservedAt", "reason",
    "detectionCriteria", "assetIdentity"
  ].filter(key => Object.hasOwn(event, key)).map(key => [key, event[key]]));
}

function validateSnapshot(snapshot) {
  assert(isRecord(snapshot) && /^[a-f0-9]{40}$/.test(snapshot.generation ?? ""),
    "INVALID_DISCOVERY_GENERATION");
  assert(["complete", "partial", "stale", "unavailable"].includes(snapshot.status),
    "INVALID_DISCOVERY_STATUS");
  if (snapshot.status === "unavailable") {
    assert(Number.isSafeInteger(snapshot.readAt), "INVALID_DISCOVERY_READ_TIME");
    return snapshot.readAt;
  }
  const asOf = isoMs(snapshot.observedAt);
  assert(asOf !== null && (snapshot.status === "stale" || asOf <= snapshot.readAt),
    "INVALID_DISCOVERY_TIMESTAMP");
  assert(Array.isArray(snapshot.events), "INVALID_DISCOVERY_EVENTS");
  const ids = new Set();
  for (const event of snapshot.events) {
    assert(isRecord(event) && EVENT_ID.test(event.eventId ?? "") &&
      typeof event.id === "string" && /^[a-z0-9-]+$/.test(event.id) &&
      ["new", "reentry", "breakout"].includes(event.type) &&
      event.version === 1 && (event.rank === null ||
        Number.isInteger(event.rank) && event.rank >= 1 && event.rank <= 1000) &&
      typeof event.detectedAt === "string" && isoMs(event.detectedAt) !== null &&
      isRecord(event.assetIdentity) && event.assetIdentity.provider === "coingecko" &&
      event.assetIdentity.id === event.id, "INVALID_DISCOVERY_EVENT");
    assert(!ids.has(event.eventId), "DUPLICATE_DISCOVERY_EVENT");
    ids.add(event.eventId);
  }
  return asOf;
}

function arm() {
  return {cash: INITIAL_CASH, grossCash: INITIAL_CASH, untradeableBaseDust: 0,
    positions: [], closed: [], closedCount: 0};
}

export function createForwardState() {
  return {
    schema: FORWARD_SCHEMA,
    settlementCurrency: SETTLEMENT_CURRENCY,
    cashCurrency: SETTLEMENT_CURRENCY,
    initialCashPerArm: INITIAL_CASH,
    entryBudget: ENTRY_BUDGET,
    exposureCap: EXPOSURE_CAP,
    quoteFeed: {status: "idle", reason: "no_quote_requested", source: "okx-eea-public-depth"},
    costPolicy: {...COST_POLICY},
    generation: null,
    detections: {},
    totalDetected: 0,
    paperOpenedCount: 0,
    ledgerArchives: [],
    depthArchives: [],
    depthArchiveRawBytes: 0,
    appliedQuoteIds: [],
    arms: Object.fromEntries(POLICIES.map(policy => [policy, arm()])),
    journal: [],
    lastObservation: null
  };
}

export function prepareForwardState(state) {
  if (state?.schema === FORWARD_SCHEMA) state.depthArchives ??= [];
  if (state?.schema === FORWARD_SCHEMA) state.depthArchiveRawBytes ??= 0;
  if (state?.schema === FORWARD_SCHEMA && state.lastObservation === null &&
      state.quoteFeed?.reason === "executable_depth_feed_not_connected") {
    state.quoteFeed = {status: "idle", reason: "no_quote_requested", source: "okx-eea-public-depth"};
  }
  if (state?.schema === FORWARD_SCHEMA && state.totalDetected === undefined) {
    assert(state.settlementCurrency === SETTLEMENT_CURRENCY &&
      isRecord(state.detections) && isRecord(state.arms),
    "INVALID_FORWARD_STATE");
    state.totalDetected = Object.keys(state.detections).length;
    state.paperOpenedCount = Object.values(state.detections)
      .filter(record => record.status === "paper_opened").length;
    state.ledgerArchives = [];
    for (const account of Object.values(state.arms)) {
      account.closedCount = account.closed.length;
      account.untradeableBaseDust ??= 0;
    }
    return state;
  }
  if (state?.schema !== LEGACY_FORWARD_SCHEMA || state.settlementCurrency !== "USDT") return state;
  assert(state.cashCurrency === undefined &&
    state.initialCashPerArm === INITIAL_CASH && state.entryBudget === ENTRY_BUDGET &&
    state.exposureCap === EXPOSURE_CAP && JSON.stringify(state.costPolicy) === JSON.stringify(COST_POLICY) &&
    isRecord(state.detections) && isRecord(state.arms) &&
    POLICIES.every(policy => isRecord(state.arms[policy]) &&
      state.arms[policy].cash === INITIAL_CASH &&
      state.arms[policy].grossCash === INITIAL_CASH &&
      Array.isArray(state.arms[policy].positions) && state.arms[policy].positions.length === 0 &&
      Array.isArray(state.arms[policy].closed) && state.arms[policy].closed.length === 0) &&
    Array.isArray(state.appliedQuoteIds) && state.appliedQuoteIds.length === 0 &&
    Array.isArray(state.journal) && state.journal.every(row => row.type === "detected") &&
    state.lastObservation === null, "LEGACY_FORWARD_STATE_NOT_MIGRATABLE");
  const migrated = createForwardState();
  migrated.generation = state.generation;
  migrated.detections = structuredClone(state.detections);
  migrated.totalDetected = Object.keys(migrated.detections).length;
  for (const [eventId, record] of Object.entries(migrated.detections)) {
    assert(record.eventId === eventId && record.status === "awaiting_quote" &&
      record.entryAt === null && record.lastQuoteAt === null,
    "LEGACY_FORWARD_STATE_NOT_MIGRATABLE");
    record.market = null;
    record.marketStatus = "unknown";
    record.pending = {reasonCode: "no_verified_okx_usdc_market",
      since: record.pending?.since ?? record.detectedAt};
  }
  migrated.journal = structuredClone(state.journal);
  migrated.journal.push({type: "paper_account_reset", fromCurrency: "USDT",
    toCurrency: SETTLEMENT_CURRENCY, reason: "new_simulated_account_no_parity_conversion"});
  return migrated;
}

function validateState(state) {
  assert(isRecord(state) && state.schema === FORWARD_SCHEMA &&
    state.settlementCurrency === SETTLEMENT_CURRENCY &&
    state.cashCurrency === SETTLEMENT_CURRENCY &&
    JSON.stringify(state.costPolicy) === JSON.stringify(COST_POLICY) &&
    isRecord(state.detections) && isRecord(state.arms) &&
    POLICIES.every(policy => isRecord(state.arms[policy]) &&
    Array.isArray(state.arms[policy].positions) && Array.isArray(state.arms[policy].closed) &&
    Number.isSafeInteger(state.arms[policy].closedCount ?? state.arms[policy].closed.length)) &&
    Number.isSafeInteger(state.totalDetected) && state.totalDetected >= 0 &&
    Number.isSafeInteger(state.paperOpenedCount) && state.paperOpenedCount >= 0 &&
    Array.isArray(state.ledgerArchives) &&
    Array.isArray(state.depthArchives) &&
    Number.isSafeInteger(state.depthArchiveRawBytes) && state.depthArchiveRawBytes >= 0 &&
    Array.isArray(state.appliedQuoteIds) && Array.isArray(state.journal),
  "INVALID_FORWARD_STATE");
}

function reasonFor(event) {
  if (typeof event.rank !== "number" || !Number.isInteger(event.rank) ||
      typeof event.detectedAt !== "string" || !isRecord(event.detectionCriteria)) {
    return "detection_metadata_incomplete";
  }
  return "no_verified_okx_usdc_market";
}

function stepSizeValid(value, step) {
  const units = value / step;
  return Number.isFinite(units) && Math.abs(units - Math.round(units)) < 1e-8;
}

function consume(levels, quantity, side, tickSize, stepSize, allowPartial = false) {
  assert(stepSizeValid(quantity, stepSize), "UNTRADEABLE_LOT_DUST");
  assert(Array.isArray(levels) && levels.length > 0, `MISSING_${side.toUpperCase()}_DEPTH`);
  let remaining = quantity;
  let notional = 0;
  let filled = 0;
  let previous = null;
  for (const level of levels) {
    assert(Array.isArray(level) && level.length === 2 &&
      finitePositive(level[0]) && finitePositive(level[1]) &&
      stepSizeValid(level[0], tickSize) && stepSizeValid(level[1], stepSize),
    "INVALID_DEPTH_LEVEL");
    assert(previous === null || (side === "asks" ? level[0] > previous : level[0] < previous),
      "UNORDERED_DEPTH");
    previous = level[0];
    const used = Math.min(remaining, level[1]);
    filled += used;
    notional += used * level[0];
    remaining -= used;
    if (remaining <= Math.max(1e-12, quantity * 1e-12)) {
      return {quantity, notional, vwap: notional / quantity};
    }
  }
  return allowPartial && filled > 0 ? {quantity: filled, notional, vwap: notional / filled} : null;
}

function validatedQuote(event, quote, readAt) {
  const mapping = quote?.marketMapping;
  const marketAt = Number.isSafeInteger(mapping?.observedAt) ? mapping.observedAt : null;
  if (!isRecord(quote) || quote.status !== "active" ||
      quote.canonicalAssetId !== event.id || quote.venue !== "okx-eea" ||
      quote.quoteCurrency !== SETTLEMENT_CURRENCY ||
      quote.identitySource !== "coingecko-okx-ticker" ||
      !isRecord(mapping) || mapping.provider !== "coingecko" ||
      mapping.canonicalAssetId !== event.id || mapping.venue !== "okx-eea" ||
      mapping.instrument !== quote.market || mapping.base !== quote.base ||
      mapping.quoteCurrency !== SETTLEMENT_CURRENCY ||
      mapping.identitySource !== "coingecko-okx-ticker" ||
      mapping.regionalAvailability !== "public_eea_instrument_live" ||
      mapping.accountEligibility !== "unverified" ||
      quote.market !== `${quote.base}-${SETTLEMENT_CURRENCY}` ||
      !Number.isSafeInteger(quote.sourceTime) || !Number.isSafeInteger(quote.receivedAt) ||
      quote.sourceTime < isoMs(event.detectedAt) || quote.sourceTime > quote.receivedAt ||
      quote.receivedAt > readAt || quote.receivedAt - quote.sourceTime > MAX_QUOTE_AGE ||
      readAt - quote.receivedAt < 0 || readAt - quote.sourceTime > MAX_QUOTE_AGE ||
      marketAt === null || marketAt > quote.receivedAt ||
      quote.receivedAt - marketAt > MAX_QUOTE_AGE ||
      !finitePositive(quote.tickSize) || !finitePositive(quote.stepSize) ||
      !finitePositive(quote.minimumQuantity) ||
      quote.feeTreatment?.policy !== COST_POLICY.id ||
      quote.feeTreatment?.version !== COST_POLICY.version ||
      quote.feeTreatment?.feeBpsPerSide !== COST_POLICY.feeBpsPerSide ||
      quote.feeTreatment?.status !== "modeled_unverified" ||
      quote.feeTreatment?.currency !== SETTLEMENT_CURRENCY) return null;
  return {sourceTime: quote.sourceTime};
}

export function isUsableForwardQuote(event, quote, readAt) {
  return Boolean(validatedQuote(event, quote, readAt));
}

function entryExecution(quote) {
  if (!Array.isArray(quote.bids) || !Array.isArray(quote.asks) ||
      !finitePositive(quote.bids[0]?.[0]) || !finitePositive(quote.asks[0]?.[0]) ||
      quote.bids[0][0] >= quote.asks[0][0]) return null;
  const quantity = ENTRY_BUDGET / (quote.asks?.[0]?.[0] * (1 + FEE));
  if (!finitePositive(quantity)) return null;
  const roundedQuantity = Math.floor(quantity / quote.stepSize + 1e-10) * quote.stepSize;
  if (roundedQuantity < quote.minimumQuantity || !stepSizeValid(roundedQuantity, quote.stepSize)) return null;
  let buy;
  let bid;
  try {
    buy = consume(quote.asks, roundedQuantity, "asks", quote.tickSize, quote.stepSize);
    bid = consume(quote.bids, roundedQuantity, "bids", quote.tickSize, quote.stepSize);
  } catch {
    return null;
  }
  if (!buy || !bid) return null;
  const cost = buy.notional * (1 + FEE);
  if (cost > ENTRY_BUDGET + 1e-8) return null;
  return {quantity: roundedQuantity, buy, bid, cost, sourceTime: quote.sourceTime};
}

function observationReason(event, quote, readAt) {
  if (!isRecord(quote)) return "executable_depth_unavailable";
  if (quote.status === "unavailable") {
    return ["no_verified_okx_usdc_market", "ambiguous_provider_market_mapping",
      "regional_instrument_unavailable", "stale_or_future_book", "missing_executable_depth",
      "instrument_identity_mismatch", "market_depth_unavailable",
      "canonical_asset_not_found", "provider_rate_limited", "provider_http_error",
      "public_data_unavailable"].includes(quote.reasonCode)
      ? quote.reasonCode : "executable_depth_unavailable";
  }
  if (!Number.isSafeInteger(quote.sourceTime) || !Number.isSafeInteger(quote.receivedAt)) {
    return "source_time_unavailable";
  }
  if (quote.sourceTime < isoMs(event.detectedAt)) return "quote_predates_detection";
  if (quote.sourceTime > quote.receivedAt || quote.receivedAt > readAt) return "invalid_quote_time";
  if (quote.receivedAt - quote.sourceTime > MAX_QUOTE_AGE ||
      readAt - quote.sourceTime > MAX_QUOTE_AGE) return "stale_quote";
  if (quote.venue !== "okx-eea" || quote.quoteCurrency !== SETTLEMENT_CURRENCY ||
      quote.identitySource !== "coingecko-okx-ticker") return "unverified_quote_identity";
  if (!Array.isArray(quote.bids) || !Array.isArray(quote.asks)) return "missing_executable_depth";
  return "insufficient_full_size_depth";
}

function canEnter(state, cost) {
  return POLICIES.every(policy => {
    const account = state.arms[policy];
    return account.cash + 1e-8 >= cost &&
      account.positions.reduce((sum, position) => sum + position.cost, 0) + cost <= EXPOSURE_CAP + 1e-8;
  });
}

function assetAlreadyHeld(state, event) {
  return POLICIES.some(policy => state.arms[policy].positions.some(position =>
    position.assetId === event.id && position.eventId !== event.eventId));
}

function updatePendingExit(state, policy, position, dueAt, observedAt, reason) {
  const prior = position.pendingExit;
  const first = !prior;
  if (prior && observedAt <= prior.lastObservedAt) return;
  position.pendingExit = {
    dueAt,
    firstObservedAt: prior?.firstObservedAt ?? observedAt,
    reason,
    lastObservedAt: Math.max(prior?.lastObservedAt ?? observedAt, observedAt)
  };
  state.journal.push({type: first ? "pending_exit" : "pending_exit_update",
    policy, eventId: position.eventId, assetId: position.assetId,
    ...position.pendingExit});
}

// A fresh partial bid is evidence for its quoted fraction only. Only a
// full bid satisfying the original lot and minimum rules may mark or close.
function measureExitBid(position, quote) {
  const {quantity} = position;
  const aligned = stepSizeValid(quantity, quote.stepSize);
  const lotQuantity = aligned ? quantity : Math.floor(quantity / quote.stepSize) * quote.stepSize;
  const lotDust = quantity - lotQuantity;
  const result = {status: "observed", sourceTime: quote.sourceTime, receivedAt: quote.receivedAt,
    heldQuantity: quantity, lotDust, sellableQuantity: 0, grossProceeds: 0,
    modeledFee: 0, netProceeds: 0, fullSize: false};
  if (lotQuantity < quote.minimumQuantity) return {...result, reason: "below_minimum_exit"};
  const depth = consume(quote.bids, lotQuantity, "bids", quote.tickSize, quote.stepSize, true);
  if (!depth || depth.quantity + quote.stepSize * 1e-8 < quote.minimumQuantity)
    return {...result, reason: "insufficient_full_size_bid"};
  const fullSize = aligned && depth.quantity === quantity;
  return {...result, sellableQuantity: depth.quantity, grossProceeds: depth.notional,
    modeledFee: depth.notional * FEE, netProceeds: depth.notional * (1 - FEE),
    fullSize, reason: fullSize ? null : (aligned ? "insufficient_full_size_bid" : "untradeable_lot_dust")};
}

function unavailableExit(reason, observedAt) {
  return {status: "unavailable", reason, observedAt};
}

function processExit(state, event, quote, validated, sourceTime, readAt) {
  const verifiedSizes = [];
  for (const policy of POLICIES) {
    const account = state.arms[policy];
    for (const position of [...account.positions]) {
      if (position.assetId !== event.id) continue;
      const dueAt = HORIZONS[policy] ? position.enteredAt + HORIZONS[policy] * DAY : null;
      if (!validated || validated.sourceTime !== sourceTime) {
        const observedAt = quote.receivedAt;
        const latestAt = position.exitDepth?.receivedAt ?? position.exitDepth?.observedAt ??
          position.lastBid?.receivedAt ?? 0;
        if (Number.isSafeInteger(observedAt) && observedAt >= latestAt && observedAt <= readAt) {
          position.exitDepth = unavailableExit(observationReason(event, quote, readAt), observedAt);
        }
        if (dueAt !== null && sourceTime >= dueAt) {
          updatePendingExit(state, policy, position, dueAt, sourceTime,
            observationReason(event, quote, readAt));
        }
        continue;
      }
      if (sourceTime <= position.lastQuoteAt) continue;
      if (position.market !== quote.market) {
        position.exitDepth = unavailableExit("market_identity_changed", readAt);
        if (dueAt !== null && sourceTime >= dueAt) {
          updatePendingExit(state, policy, position, dueAt, sourceTime, "market_identity_changed");
        }
        continue;
      }
      position.lastQuoteAt = sourceTime;
      try {
        position.exitDepth = measureExitBid(position, quote);
      } catch {
        position.exitDepth = unavailableExit("invalid_bid_depth", readAt);
      }
      const depth = position.exitDepth;
      if (!depth.fullSize) {
        if (dueAt !== null && sourceTime >= dueAt) {
          updatePendingExit(state, policy, position, dueAt, sourceTime, depth.reason);
        }
        continue;
      }
      const heldQuote = {vwap: depth.grossProceeds / position.quantity, notional: depth.grossProceeds};
      verifiedSizes.push({policy, side: "bid", quantity: position.quantity});
      const trend = policy === "trend" && sourceTime >= position.enteredAt + 7 * DAY &&
        heldQuote.vwap <= position.peakBid * 0.8;
      if (!trend && (dueAt === null || sourceTime < dueAt)) {
        position.peakBid = Math.max(position.peakBid, heldQuote.vwap);
        position.lastBid = {at: sourceTime, receivedAt: quote.receivedAt,
          bidVwap: heldQuote.vwap, grossValue: heldQuote.notional,
          netValue: heldQuote.notional * (1 - FEE)};
        continue;
      }
      const grossProceeds = heldQuote.notional;
      const netProceeds = grossProceeds * (1 - FEE);
      const closed = {eventId: position.eventId, assetId: position.assetId,
        enteredAt: position.enteredAt, exitedAt: readAt, quoteAt: sourceTime, quantity: position.quantity,
        bidVwap: heldQuote.vwap, grossProceeds, netProceeds,
        netPnl: netProceeds - position.cost, settlementCurrency: SETTLEMENT_CURRENCY,
        costPolicy: COST_POLICY.id, costPolicyVersion: COST_POLICY.version};
      const exitDueAt = dueAt ?? quote.receivedAt;
      const exitTiming = {trigger: dueAt === null ? "observed_trend" : "holding_deadline",
        dueAt: exitDueAt, firstSufficientBidReceivedAt: quote.receivedAt,
        bidDelayMs: quote.receivedAt - exitDueAt, fillDelayMs: readAt - exitDueAt,
        previousGapReason: position.pendingExit?.reason ?? null, rightCensored: false};
      closed.exitTiming = exitTiming;
      account.lastExit = {eventId: position.eventId, assetId: position.assetId,
        quantity: position.quantity, netProceeds, modeledFee: depth.modeledFee,
        quoteAt: sourceTime, exitedAt: readAt, ...exitTiming};
      account.cash += netProceeds;
      account.grossCash += grossProceeds;
      account.positions.splice(account.positions.indexOf(position), 1);
      account.closed.push(closed);
      account.closedCount = (account.closedCount ?? 0) + 1;
      state.journal.push({type: "paper_exit", policy, ...closed,
        cashAfter: account.cash, untradeableBaseDust: account.untradeableBaseDust});
      if (position.pendingExit) {
        state.journal.push({type: "pending_exit_resolved", policy,
          ...position.pendingExit, eventId: position.eventId, resolvedAt: readAt});
      }
    }
  }
  return verifiedSizes;
}

function ingestDetection(state, event) {
  const metadata = detectionMetadata(event);
  const metadataHash = fingerprint(metadata);
  const existing = state.detections[event.eventId];
  if (existing) {
    assert(existing.metadataHash === metadataHash, "IMMUTABLE_DETECTION_CHANGED");
    return existing;
  }
  const cohort = "unknown_listing_age";
  const record = {
    eventId: event.eventId,
    metadata,
    metadataHash,
    market: null,
    marketStatus: "unknown",
    cohort,
    detectedAt: isoMs(event.detectedAt),
    status: "awaiting_quote",
    pending: {reasonCode: reasonFor(event), since: isoMs(event.detectedAt)},
    entryAt: null,
    lastQuoteAt: null
  };
  state.detections[event.eventId] = record;
  state.totalDetected = (state.totalDetected ?? 0) + 1;
  state.journal.push({type: "detected", eventId: event.eventId,
    assetId: event.id, detectedAt: record.detectedAt, cohort,
    reasonCode: record.pending.reasonCode});
  return record;
}

function enter(state, event, record, quote, validated, execution, readAt) {
  if (record.status !== "awaiting_quote") return;
  if (!execution) {
    record.pending = {reasonCode: observationReason(event, quote, readAt),
      since: record.pending?.since ?? record.detectedAt};
    return;
  }
  if (!canEnter(state, execution.cost)) {
    record.pending = {reasonCode: "paired_cash_or_exposure_limit",
      since: record.pending?.since ?? record.detectedAt};
    return;
  }
  if (assetAlreadyHeld(state, event)) {
    record.pending = {reasonCode: "duplicate_asset_allocation",
      since: record.pending?.since ?? record.detectedAt};
    return;
  }
  for (const policy of POLICIES) {
    const account = state.arms[policy];
    account.cash -= execution.cost;
    account.grossCash -= execution.buy.notional;
    account.positions.push({
      eventId: event.eventId, assetId: event.id, market: quote.market,
      cohort: record.cohort, policy, enteredAt: readAt,
      quantity: execution.quantity, cost: execution.cost,
      rawEntry: execution.buy.notional, entryAskVwap: execution.buy.vwap,
      peakBid: execution.bid.vwap, pendingExit: null, lastQuoteAt: validated.sourceTime,
      untradeableBaseDust: 0,
      exitDepth: {status: "observed", sourceTime: validated.sourceTime, receivedAt: quote.receivedAt,
        heldQuantity: execution.quantity, lotDust: 0, sellableQuantity: execution.quantity,
        grossProceeds: execution.bid.notional, modeledFee: execution.bid.notional * FEE,
        netProceeds: execution.bid.notional * (1 - FEE), fullSize: true, reason: null},
      lastBid: {at: validated.sourceTime, receivedAt: quote.receivedAt,
        bidVwap: execution.bid.vwap, grossValue: execution.bid.notional,
        netValue: execution.bid.notional * (1 - FEE)}
    });
  }
  record.status = "paper_opened";
  state.paperOpenedCount = (state.paperOpenedCount ?? 0) + 1;
  record.pending = null;
  record.entryAt = readAt;
  record.lastQuoteAt = validated.sourceTime;
  record.entry = {
    observationAgeMs: quote.receivedAt - record.detectedAt,
    timeToEntryMs: readAt - record.detectedAt,
    observationDelayMs: quote.receivedAt - validated.sourceTime,
    quoteAt: validated.sourceTime, market: quote.market,
    verifiedSize: execution.quantity, amountStep: quote.stepSize,
    askVwap: execution.buy.vwap, bidVwap: execution.bid.vwap,
    costPolicy: COST_POLICY.id, costPolicyVersion: COST_POLICY.version
  };
  state.journal.push({type: "paired_paper_entry", eventId: event.eventId,
    assetId: event.id, cohort: record.cohort, detectedAt: record.detectedAt,
    enteredAt: readAt,
    ...record.entry, quantity: execution.quantity, cost: execution.cost,
    settlementCurrency: SETTLEMENT_CURRENCY,
    cashAfter: state.arms.hold7.cash, untradeableBaseDust: 0});
}

function status(state, snapshot, generatedAt) {
  const detections = Object.values(state.detections);
  const pendingExits = POLICIES.flatMap(policy => state.arms[policy].positions
    .filter(position => position.pendingExit)
    .map(position => ({policy, eventId: position.eventId, assetId: position.assetId,
      ...position.pendingExit, rightCensored: true,
      waitingMs: Math.max(0, generatedAt - position.pendingExit.dueAt)})));
  const observedAt = snapshot ? isoMs(snapshot.observedAt) : null;
  const rawAge = observedAt === null ? null : generatedAt - observedAt;
  const ageMs = rawAge === null ? null : Math.max(0, rawAge);
  const lastObservation = state.lastObservation ? {
    ...state.lastObservation,
    ageMs: Math.max(0, generatedAt - state.lastObservation.sourceTime),
    stale: generatedAt < state.lastObservation.sourceTime ||
      generatedAt - state.lastObservation.sourceTime > MAX_QUOTE_AGE
  } : null;
  const quoteFeed = {...state.quoteFeed,
    stale: !state.lastObservation ||
      generatedAt < state.lastObservation.sourceTime ||
      generatedAt - state.lastObservation.sourceTime > MAX_QUOTE_AGE};
  const arms = Object.fromEntries(POLICIES.map(policy => {
    const account = state.arms[policy];
    let grossEquity = account.grossCash;
    let netEquity = account.cash;
    let unavailable = false;
    const holdings = account.positions.map(position => {
      const mark = position.lastBid;
      const markAge = mark ? generatedAt - mark.at : null;
      const observed = position.exitDepth;
      const freshDepth = observed?.status === "observed" &&
        generatedAt >= observed.sourceTime && generatedAt - observed.sourceTime <= MAX_QUOTE_AGE;
      const usable = markAge !== null && markAge >= 0 && markAge <= MAX_QUOTE_AGE &&
        (!observed || (freshDepth && observed.fullSize));
      if (!usable) unavailable = true;
      if (usable) {
        grossEquity += mark.grossValue;
        netEquity += mark.netValue;
      }
      return {eventId: position.eventId, assetId: position.assetId,
        settlementCurrency: SETTLEMENT_CURRENCY,
        quantity: position.quantity, lastBidAt: mark?.at ?? null,
        exitDepth: freshDepth ? observed : {
          status: "unavailable", reason: observed?.reason && observed.status === "unavailable"
            ? observed.reason : (observed ? "stale_quote" : "no_depth_observation"),
          heldQuantity: position.quantity, sellableQuantity: null, netProceeds: null,
          lotDust: null, lastObservedAt: observed?.sourceTime ?? observed?.observedAt ?? null
        },
        valuationType: usable ? "full_size_bid" : "unavailable",
        status: usable ? "valued" : "stale_or_missing_bid"};
    });
    return [policy, {
      currency: SETTLEMENT_CURRENCY,
      cash: account.cash,
      untradeableBaseDust: account.untradeableBaseDust,
      grossEquity: unavailable ? null : grossEquity,
      netEquity: unavailable ? null : netEquity,
      open: account.positions.length,
      closed: account.closedCount ?? account.closed.length,
      pendingExit: account.positions.filter(position => position.pendingExit).length,
      holdings, lastExit: account.lastExit ?? null
    }];
  }));
  return {
    schema: FORWARD_SCHEMA, generatedAt,
    source: {generation: snapshot?.generation ?? null,
      observedAt,
      status: snapshot?.status ?? "unavailable",
      reason: snapshot?.reason ?? (snapshot ? null : "discovery_feed_unavailable"),
      ageMs, stale: !snapshot || snapshot.status !== "complete" ||
        rawAge === null || rawAge < 0 || rawAge > 30 * 60_000},
    settlementCurrency: SETTLEMENT_CURRENCY,
    initialCashPerArm: INITIAL_CASH,
    entryBudget: ENTRY_BUDGET,
    exposureCap: EXPOSURE_CAP,
    quoteFeed,
    costPolicy: {...COST_POLICY},
    counts: {
      detected: Math.max(state.totalDetected ?? 0, detections.length),
      awaitingQuote: detections.filter(record => record.status === "awaiting_quote").length,
      paperOpened: Math.max(state.paperOpenedCount ?? 0,
        detections.filter(record => record.status === "paper_opened").length),
      pendingExit: pendingExits.length
    },
    lastObservation,
    pendingExits,
    arms
  };
}

export function forwardQuoteFingerprint(quote) {
  return fingerprint(stable(quote));
}

export function advanceForwardPaper({state = createForwardState(), snapshot = null,
  quotes = [], now = Date.now(), recordedQuoteIds = null, allowEntries = true}) {
  validateState(state);
  assert(Number.isSafeInteger(now) && now >= 0 && Array.isArray(quotes), "INVALID_FORWARD_INPUT");
  if (recordedQuoteIds !== null) {
    assert(Array.isArray(recordedQuoteIds) && recordedQuoteIds.length === quotes.length &&
      recordedQuoteIds.every(id => id === null || typeof id === "string" && /^[a-f0-9]{64}$/.test(id)),
    "INVALID_RECORDED_QUOTE_IDS");
  }
  const next = structuredClone(state);
  let sourceSnapshot = snapshot;
  let snapshotTime = now;
  if (snapshot) {
    snapshotTime = validateSnapshot(snapshot);
    if (snapshot.status !== "unavailable") {
      for (const event of snapshot.events) {
        ingestDetection(next, event);
      }
      next.generation = snapshot.generation;
    }
  }
  const events = new Map(Object.values(next.detections).map(record =>
    [record.eventId, record.metadata]));
  for (const [index, quote] of quotes.entries()) {
    assert(isRecord(quote) && EVENT_ID.test(quote.eventId ?? ""), "INVALID_QUOTE_EVENT_ID");
    const event = events.get(quote.eventId);
    const record = next.detections[quote.eventId];
    assert(event && record, "QUOTE_EVENT_NOT_DETECTED");
    const quoteId = recordedQuoteIds?.[index] ?? forwardQuoteFingerprint(quote);
    if (next.appliedQuoteIds.includes(quoteId)) continue;
    next.appliedQuoteIds.push(quoteId);
    if (next.appliedQuoteIds.length > 20_000) next.appliedQuoteIds.splice(0, 10_000);
    const observationEvent = {...event, market: record.market, marketStatus: record.marketStatus};
    const validated = validatedQuote(observationEvent, quote, now);
    const sourceTime = Number.isSafeInteger(quote.sourceTime) && quote.sourceTime <= now
      ? quote.sourceTime : now;
    if (validated && record.lastQuoteAt !== null && validated.sourceTime <= record.lastQuoteAt) continue;
    const execution = allowEntries && validated && record.status === "awaiting_quote"
      ? entryExecution(quote) : null;
    const verifiedSizes = processExit(next, observationEvent, quote, validated, sourceTime, now);
    if (allowEntries) enter(next, observationEvent, record, quote, validated, execution, now);
    if (validated) {
      record.lastQuoteAt = validated.sourceTime;
      record.market = structuredClone(quote.marketMapping);
      record.marketStatus = "verified";
      next.quoteFeed = {status: "available", source: "okx-eea-public-depth",
        regionalAvailability: quote.marketMapping.regionalAvailability,
        accountEligibility: quote.marketMapping.accountEligibility,
        feePolicy: COST_POLICY.id, feePolicyVersion: COST_POLICY.version};
    } else if (quote.status === "unavailable") {
      next.quoteFeed = {status: "unavailable", reason: quote.reasonCode,
        source: "okx-eea-public-depth", accountEligibility: "unverified"};
    }
    if (validated) {
      const last = next.lastObservation;
      if (!last || quote.receivedAt >= last.receivedAt) {
        next.lastObservation = {eventId: quote.eventId, market: quote.market,
          sourceTime: validated.sourceTime, receivedAt: quote.receivedAt,
          quoteCurrency: SETTLEMENT_CURRENCY,
          observationDelayMs: quote.receivedAt - validated.sourceTime,
          entrySizeVerified: Boolean(execution),
          heldSizesVerified: verifiedSizes.length > 0,
          verifiedSizes,
          reasonCode: next.detections[quote.eventId].pending?.reasonCode ?? null};
      }
    }
  }
  for (const policy of POLICIES) {
    for (const position of next.arms[policy].positions) {
      const dueAt = HORIZONS[policy] ? position.enteredAt + HORIZONS[policy] * DAY : null;
      if (dueAt !== null && now >= dueAt &&
          (!position.pendingExit || position.pendingExit.lastObservedAt < now)) {
        updatePendingExit(next, policy, position, dueAt, now,
          position.pendingExit?.reason ?? "executable_depth_unavailable");
      }
    }
  }
  if (!sourceSnapshot) {
    sourceSnapshot = sourceSnapshot ?? {status: "unavailable", reason: "discovery_feed_unavailable"};
  }
  const report = status(next, sourceSnapshot, now);
  report.lastSnapshotGeneration = sourceSnapshot?.generation ?? null;
  report.lastSnapshotAt = snapshotTime;
  return {state: next, report};
}

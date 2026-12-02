const DAY = 86_400_000;
const PRICE_FRESHNESS_MS = 30 * 60_000;
const CONTEMPORANEOUS_SIGNAL_WINDOW_MS = 30 * 60_000;
const HORIZONS = [
  {days: 1, toleranceMs: 6 * 60 * 60_000},
  {days: 7, toleranceMs: 12 * 60 * 60_000},
  {days: 30, toleranceMs: 24 * 60 * 60_000}
];
const PEER_GROUP_SIZE = 5;

const isRecord = value => value !== null && typeof value === "object" && !Array.isArray(value);
const time = value => {
  const parsed = typeof value === "string" ? Date.parse(value) : value;
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : null;
};
const bandFor = rank => !Number.isInteger(rank) ? null : rank >= 101 && rank <= 500 ? "101-500"
  : rank >= 501 && rank <= 1000 ? "501-1000" : null;
const compareText = (a, b) => a < b ? -1 : a > b ? 1 : 0;

function snapshotTime(row) {
  return time(row.discovery?.observedAt);
}

function rankCoverageStatus(discovery) {
  return discovery.coverage?.rankCoverage?.status ?? discovery.coverage?.status ?? "unknown";
}

function usablePrice(asset, observedAt) {
  const price = asset?.metrics?.priceUsd;
  const sourceAt = time(asset?.observedAt);
  return asset?.fresh === true && Number.isFinite(price) && price > 0 &&
    sourceAt !== null && sourceAt <= observedAt && observedAt - sourceAt <= PRICE_FRESHNESS_MS
    ? {price, sourceAt} : null;
}

function summarizeValues(values) {
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
}

function collectEvents(input) {
  const seen = new Set();
  const events = [];
  const excludedEvents = [];
  const snapshots = input.snapshots;
  const firstAt = snapshotTime(snapshots[0]);
  const lastAt = snapshotTime(snapshots.at(-1));
  let signalHistoryComplete = true;

  for (let index = 0; index < snapshots.length; index += 1) {
    const row = snapshots[index];
    const discovery = row.discovery;
    const observedAt = snapshotTime(row);
    if (!isRecord(discovery) || !Array.isArray(discovery.assets) ||
        !Array.isArray(discovery.signals) || observedAt === null) {
      throw new Error("INVALID_DISCOVERY_SNAPSHOT");
    }
    if (index && observedAt < snapshotTime(snapshots[index - 1])) {
      throw new Error("DISCOVERY_SNAPSHOTS_NOT_CHRONOLOGICAL");
    }
    if (Number.isSafeInteger(discovery.signalCount) &&
        discovery.signalCount > discovery.signals.length) signalHistoryComplete = false;

    const currentAssets = new Map();
    const duplicateAssetIds = new Set();
    for (const asset of discovery.assets) {
      if (typeof asset?.id !== "string" || !asset.id) continue;
      if (currentAssets.has(asset.id)) duplicateAssetIds.add(asset.id);
      else currentAssets.set(asset.id, asset);
    }
    for (const event of discovery.signals) {
      if (event?.type !== "breakout") continue;
      const detectedAt = time(event.detectedAt);
      if (detectedAt === null || detectedAt > observedAt) {
        throw new Error("INVALID_OR_FUTURE_BREAKOUT_EVENT");
      }
    }
    const recentBreakouts = new Set(discovery.signals
      .filter(event => event?.type === "breakout" && typeof event.id === "string")
      .filter(event => {
        const detectedAt = time(event.detectedAt);
        return detectedAt !== null && detectedAt <= observedAt &&
          detectedAt >= observedAt - CONTEMPORANEOUS_SIGNAL_WINDOW_MS;
      })
      .map(event => event.id));
    const snapshotEvents = discovery.signals
      .filter(event => event?.type === "breakout")
      .sort((a, b) => compareText(String(a?.eventId ?? ""), String(b?.eventId ?? "")));

    for (const event of snapshotEvents) {
      const eventId = event.eventId;
      if (typeof eventId !== "string" || !eventId || seen.has(eventId)) continue;
      seen.add(eventId);
      const assetId = event.id;
      const asset = currentAssets.get(assetId);
      const band = Number.isInteger(event.rank) ? bandFor(event.rank) : null;
      const assetBand = bandFor(asset?.rank);
      const eventRow = {
        eventId,
        assetId: typeof assetId === "string" ? assetId : null,
        detectedAt: time(event.detectedAt),
        snapshotAt: observedAt,
        discoveryCommitSha: row.discoveryPin?.commitSha ?? null,
        discoveryBlobSha: row.discoveryPin?.blobSha ?? null
      };
      if (typeof assetId !== "string" || !assetId || !asset) {
        excludedEvents.push({...eventRow, status: "excluded", reason: "missing_canonical_signal_asset"});
        continue;
      }
      if (duplicateAssetIds.has(assetId)) {
        excludedEvents.push({...eventRow, status: "incomplete", reason: "duplicate_canonical_asset_id"});
        continue;
      }
      if (!band || assetBand !== band) {
        excludedEvents.push({...eventRow, status: "excluded", reason: "signal_outside_or_changed_rank_band"});
        continue;
      }
      if (rankCoverageStatus(discovery) !== "complete") {
        excludedEvents.push({...eventRow, status: "incomplete", reason: "rank_coverage_incomplete"});
        continue;
      }
      if (!usablePrice(asset, observedAt)) {
        excludedEvents.push({...eventRow, status: "incomplete", reason: "signal_price_missing_or_stale"});
        continue;
      }
      if (Number.isSafeInteger(discovery.signalCount) &&
          discovery.signalCount > discovery.signals.length) {
        excludedEvents.push({...eventRow, status: "incomplete", reason: "signal_history_truncated"});
        continue;
      }

      const price = usablePrice(asset, observedAt);
      const concurrentIds = [...recentBreakouts]
        .filter(id => id !== assetId)
        .sort(compareText);
      const excludedAssets = [];
      const candidates = [];
      const consideredIds = new Set();
      for (const peer of discovery.assets) {
        if (typeof peer?.id !== "string" || !peer.id || !Number.isInteger(peer.rank) ||
            !bandFor(peer.rank) || consideredIds.has(peer.id)) continue;
        consideredIds.add(peer.id);
        if (peer.id === assetId) {
          excludedAssets.push({id: peer.id, rank: peer.rank, reason: "signal_asset"});
        } else if (duplicateAssetIds.has(peer.id)) {
          excludedAssets.push({id: peer.id, rank: peer.rank, reason: "duplicate_canonical_asset_id"});
        } else if (recentBreakouts.has(peer.id)) {
          excludedAssets.push({id: peer.id, rank: peer.rank, reason: "contemporaneous_breakout_signal"});
        } else if (bandFor(peer.rank) !== band) {
          continue;
        } else {
          const peerPrice = usablePrice(peer, observedAt);
          if (!peerPrice) {
            excludedAssets.push({id: peer.id, rank: peer.rank, reason: "price_missing_or_stale"});
          } else {
            candidates.push({
              id: peer.id,
              rank: peer.rank,
              entryPriceUsd: peerPrice.price,
              entryPriceAt: peerPrice.sourceAt,
              distance: Math.abs(peer.rank - asset.rank)
            });
          }
        }
      }
      candidates.sort((a, b) => a.distance - b.distance || a.rank - b.rank ||
        compareText(a.id, b.id));
      const selectedPeers = candidates.slice(0, PEER_GROUP_SIZE);
      const completeGroup = selectedPeers.length === PEER_GROUP_SIZE;
      events.push({
        ...eventRow,
        status: completeGroup ? "selected" : "incomplete",
        reason: completeGroup ? null : "insufficient_fresh_peers",
        rankBand: band,
        signalRank: event.rank,
        selectionRank: asset.rank,
        entryPriceUsd: price.price,
        entryPriceAt: price.sourceAt,
        configuredPeerGroupSize: PEER_GROUP_SIZE,
        eligiblePeerCount: candidates.length,
        selectedPeers: selectedPeers.map((peer, peerOrder) => ({
          ...peer,
          peerOrder: peerOrder + 1
        })),
        excludedAssets,
        contemporaneousBreakoutAssetIds: concurrentIds,
        signalHistoryCompleteAtSelection: true,
        horizons: []
      });
    }
  }
  return {events, excludedEvents, firstAt, lastAt, signalHistoryComplete};
}

function trackAsset(input, assetId, entryAt) {
  const observations = new Map();
  const rankHistory = [];
  const confirmedDropouts = [];
  const unconfirmedAbsences = [];
  const identityDataIssues = [];
  let lastRank;
  let previouslyObserved = false;
  let lastPresentAt = null;
  let confirmedAbsent = false;
  let unconfirmedAbsent = false;

  for (const row of input.snapshots) {
    const observedAt = snapshotTime(row);
    if (observedAt < entryAt) continue;
    const matchingAssets = row.discovery.assets.filter(item => item?.id === assetId);
    if (matchingAssets.length > 1) {
      identityDataIssues.push({observedAt, reason: "duplicate_canonical_asset_id"});
      confirmedAbsent = false;
      unconfirmedAbsent = false;
      continue;
    }
    const asset = matchingAssets[0];
    if (asset && Number.isInteger(asset.rank)) {
      previouslyObserved = true;
      lastPresentAt = observedAt;
      confirmedAbsent = false;
      unconfirmedAbsent = false;
      if (asset.rank !== lastRank) {
        rankHistory.push({observedAt, rank: asset.rank});
        lastRank = asset.rank;
      }
      const price = usablePrice(asset, observedAt);
      if (price && price.sourceAt >= entryAt) {
        const key = `${price.sourceAt}:${price.price}`;
        if (!observations.has(key)) {
          observations.set(key, {
            priceUsd: price.price,
            priceAt: price.sourceAt,
            snapshotAt: observedAt,
            rank: asset.rank,
            discoveryCommitSha: row.discoveryPin?.commitSha ?? null
          });
        }
      }
    } else if (previouslyObserved) {
      if (rankCoverageStatus(row.discovery) === "complete") {
        if (!confirmedAbsent) {
          confirmedDropouts.push({observedAt, lastPresentAt});
        }
        lastRank = undefined;
        confirmedAbsent = true;
        unconfirmedAbsent = false;
      } else {
        if (!unconfirmedAbsent) {
          unconfirmedAbsences.push({observedAt, reason: "partial_rank_coverage"});
        }
        unconfirmedAbsent = true;
        confirmedAbsent = false;
      }
    }
  }
  return {
    observations: [...observations.values()],
    rankHistory,
    confirmedDropouts,
    unconfirmedAbsences,
    identityDataIssues,
    trackingStatus: confirmedAbsent ? "dropped_out"
      : lastPresentAt === snapshotTime(input.snapshots.at(-1)) ? "present"
        : unconfirmedAbsent ? "absence_unconfirmed"
          : identityDataIssues.length ? "ambiguous_identity_data" : "not_reobserved",
    lastPresentAt
  };
}

function horizonResult(event, horizon, lastAt, tracks) {
  const targetAt = event.snapshotAt + horizon.days * DAY;
  const mature = lastAt >= targetAt + horizon.toleranceMs;
  const result = {
    days: horizon.days,
    targetAt,
    toleranceMs: horizon.toleranceMs,
    mature,
    status: mature ? "incomplete" : "immature",
    paired: false,
    missingAssetIds: [],
    signalReturnPct: null,
    meanPeerReturnPct: null,
    differencePctPoints: null,
    observations: []
  };
  if (!mature) return result;

  for (const asset of tracks) {
    const matched = asset.observations
      .filter(observation => observation.snapshotAt <= targetAt + horizon.toleranceMs &&
        Math.abs(observation.priceAt - targetAt) <= horizon.toleranceMs)
      .sort((a, b) => Math.abs(a.priceAt - targetAt) - Math.abs(b.priceAt - targetAt) ||
        a.priceAt - b.priceAt || a.snapshotAt - b.snapshotAt)[0];
    if (!matched) {
      result.missingAssetIds.push(asset.id);
      result.observations.push({
        id: asset.id,
        role: asset.role,
        status: asset.confirmedDropouts.some(dropout => dropout.observedAt <= targetAt + horizon.toleranceMs &&
          !asset.rankHistory.some(item => item.observedAt > dropout.observedAt &&
            item.observedAt <= targetAt + horizon.toleranceMs))
          ? "dropped_out_without_horizon_price" : "no_fresh_price_within_tolerance",
        trackingStatus: asset.trackingStatus
      });
    } else {
      const returnPct = (matched.priceUsd / asset.entryPriceUsd - 1) * 100;
      result.observations.push({
        id: asset.id,
        role: asset.role,
        status: "observed",
        priceUsd: matched.priceUsd,
        priceAt: matched.priceAt,
        snapshotAt: matched.snapshotAt,
        rankAtObservation: matched.rank,
        discoveryCommitSha: matched.discoveryCommitSha,
        returnPct,
        trackingStatus: asset.trackingStatus
      });
    }
  }
  if (result.missingAssetIds.length) return result;

  const signalObservation = result.observations[0];
  const peerReturns = result.observations.slice(1).map(item => item.returnPct);
  result.status = "paired";
  result.paired = true;
  result.signalReturnPct = signalObservation.returnPct;
  result.meanPeerReturnPct = summarizeValues(peerReturns);
  result.differencePctPoints = result.signalReturnPct - result.meanPeerReturnPct;
  return result;
}

function aggregateHorizon(events, horizon, windowMature, selectionIncompleteEventCount) {
  const rows = events.filter(event => event.status === "selected")
    .map(event => event.horizons.find(item => item.days === horizon.days));
  const paired = rows.filter(row => row?.paired);
  const differences = paired.map(row => row.differencePctPoints);
  const signalReturns = paired.map(row => row.signalReturnPct);
  const peerReturns = paired.map(row => row.meanPeerReturnPct);
  return {
    days: horizon.days,
    toleranceMs: horizon.toleranceMs,
    archiveWindowMature: windowMature,
    status: rows.length ? "events_observed"
      : selectionIncompleteEventCount ? "no_selected_events" : "no_events",
    selectionIncompleteEventCount,
    eventCount: rows.length,
    matureEventCount: rows.filter(row => row?.mature).length,
    immatureEventCount: rows.filter(row => !row?.mature).length,
    incompleteEventCount: rows.filter(row => row?.mature && !row?.paired).length,
    pairedSampleSize: paired.length,
    pairedPeerPairCount: paired.length * PEER_GROUP_SIZE,
    meanSignalReturnPct: summarizeValues(signalReturns),
    meanPeerReturnPct: summarizeValues(peerReturns),
    meanDifferencePctPoints: summarizeValues(differences),
    missingObservationCount: rows.reduce((sum, row) => sum + (row?.missingAssetIds.length ?? 0), 0)
  };
}

export function compareBreakoutPeers(input) {
  if (!isRecord(input) || !Array.isArray(input.snapshots) || input.snapshots.length === 0) {
    throw new Error("INVALID_DISCOVERY_INPUT");
  }
  const collected = collectEvents(input);
  for (const event of collected.events) {
    if (event.status === "selected") {
      const assets = [{
        id: event.assetId,
        role: "signal",
        entryPriceUsd: event.entryPriceUsd
      }, ...event.selectedPeers.map(peer => ({
        id: peer.id, role: "peer", entryPriceUsd: peer.entryPriceUsd
      }))];
      const tracks = assets.map(asset => ({
        ...asset,
        ...trackAsset(input, asset.id, event.snapshotAt)
      }));
      event.assetTracking = tracks.map(asset => ({
        canonicalAssetId: asset.id,
        role: asset.role,
        trackingStatus: asset.trackingStatus,
        rankHistory: asset.rankHistory,
        confirmedDropouts: asset.confirmedDropouts,
        unconfirmedAbsences: asset.unconfirmedAbsences,
        identityDataIssues: asset.identityDataIssues,
        lastPresentAt: asset.lastPresentAt
      }));
      event.horizons = HORIZONS.map(horizon =>
        horizonResult(event, horizon, collected.lastAt, tracks));
    }
  }
  const span = collected.lastAt - collected.firstAt;
  const windowMaturity = Object.fromEntries(HORIZONS.map(horizon => [
    horizon.days,
    span >= horizon.days * DAY + horizon.toleranceMs
  ]));
  return {
    schemaVersion: "MERIDIAN-SPOT-BREAKOUT-PEER-COMPARISON-1",
    source: "pinned-spot-discovery-exports",
    comparisonType: "gross USD price change; separate from forward-paper PnL",
    window: {
      from: collected.firstAt,
      to: collected.lastAt,
      durationMs: span,
      snapshots: input.snapshots.length
    },
    coverage: input.snapshots.map(row => {
      const discovery = row.discovery;
      const observedAt = snapshotTime(row);
      const bands = {"101-500": {rankedAssets: 0, freshUsdPrices: 0},
        "501-1000": {rankedAssets: 0, freshUsdPrices: 0}};
      for (const asset of discovery.assets) {
        const band = bandFor(asset?.rank);
        if (!band) continue;
        const key = band === "101-500" ? band : "501-1000";
        bands[key].rankedAssets += 1;
        if (usablePrice(asset, observedAt)) bands[key].freshUsdPrices += 1;
      }
      return {
        discoveryCommitSha: row.discoveryPin?.commitSha ?? null,
        discoveryBlobSha: row.discoveryPin?.blobSha ?? null,
        discoverySha256: row.discoveryPin?.sha256 ?? null,
        observedAt,
        rankCoverageStatus: rankCoverageStatus(discovery),
        signalCount: Number.isSafeInteger(discovery.signalCount) ? discovery.signalCount : null,
        visibleSignalCount: discovery.signals.length,
        visibleBreakoutSignalCount: discovery.signals.filter(event => event?.type === "breakout").length,
        signalHistoryComplete: !Number.isSafeInteger(discovery.signalCount) ||
          discovery.signalCount <= discovery.signals.length,
        bands
      };
    }),
    selection: {
      rankRange: [101, 1000],
      rankBands: {"101-500": [101, 500], "501-1000": [501, 1000]},
      peerGroupSize: PEER_GROUP_SIZE,
      signalHistoryComplete: collected.signalHistoryComplete,
      rankCoverageRequired: "complete",
      priceFreshnessMs: PRICE_FRESHNESS_MS,
      contemporaneousSignalWindowMs: CONTEMPORANEOUS_SIGNAL_WINDOW_MS,
      ordering: "absolute rank distance, lower rank, canonical ID (code-point order)",
      excludedPeers: ["signal asset", "contemporaneous breakout signals", "duplicate canonical asset IDs"],
      peerReplacement: false
    },
    horizons: HORIZONS.map(horizon =>
      aggregateHorizon(collected.events, horizon, windowMaturity[horizon.days],
        collected.events.filter(event => event.status !== "selected").length +
          collected.excludedEvents.length)),
    breakoutEventCount: collected.events.length + collected.excludedEvents.length,
    selectedEventCount: collected.events.filter(event => event.status === "selected").length,
    events: collected.events,
    excludedEvents: collected.excludedEvents
  };
}

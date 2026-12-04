// Inputs are private, normalized Pionex read snapshots. Market indexes are public.
const INDEX_URL = 'https://api.pionex.com/api/v1/market/indexes';
const MAX_AGE_MS = 15 * 60_000;
const THRESHOLD = 10;

function positive(value) {
  if (typeof value !== 'number' && typeof value !== 'string') return null;
  const n = Number(value);
  return Number.isFinite(n) && n > 0 ? n : null;
}

function fresh(value, now) {
  const time = typeof value === 'string' ? Date.parse(value) : value;
  return Number.isSafeInteger(time) && time <= now && now - time <= MAX_AGE_MS;
}

async function loadMarks(fetchImpl, now) {
  const marks = new Map();
  try {
    const response = await fetchImpl(INDEX_URL, {
      method: 'GET', redirect: 'error', signal: AbortSignal.timeout(10_000)
    });
    if (!response.ok) return marks;
    const body = await response.json();
    if (body?.result !== true || !Array.isArray(body.data?.indexes)) return marks;
    const received = now();
    if (!fresh(body.timestamp, received)) return marks;
    for (const row of body.data.indexes) {
      if (typeof row?.symbol !== 'string') continue;
      const price = positive(row.markPrice);
      const mark = price && fresh(row.updateTime, received) ? price : null;
      marks.set(row.symbol, marks.has(row.symbol) ? null : mark);
    }
  } catch {
    // The positions response can still provide independent venue marks.
  }
  return marks;
}

function botMark(bot, envelope, marks) {
  const {detail, wallet} = envelope ?? {};
  if (!detail || wallet.buOrderType !== 'futures_grid' ||
      (detail.buOrderId != null && String(detail.buOrderId) !== bot.botOrderId) ||
      (detail.buOrderType != null && detail.buOrderType !== wallet.buOrderType)) return null;
  const base = String(detail.base ?? '').toUpperCase().replace(/\.PERP$/, '');
  const quote = String(detail.quote ?? '').toUpperCase().replace(/\.PERP$/, '');
  if (!/^[A-Z0-9]+$/.test(base) || !/^[A-Z0-9]+$/.test(quote) || base === quote) return null;
  const inverse = ['USD', 'USDT', 'USDC'].includes(base) && quote === bot.symbol &&
    [detail.cateType, detail.buOrderData?.cateType, detail.buOrderData?.gridType, wallet.cateType]
      .some(value => String(value).toLowerCase() === 'inverse');
  if (!inverse && (base !== bot.symbol || !['USD', 'USDC', 'USDT'].includes(quote))) return null;
  const mark = marks.get(base + '_' + quote + '_PERP');
  return mark ? (inverse ? 1 / mark : mark) : null;
}

function boundaries(row) {
  if (row.side === 'NEUTRAL') {
    return [['LONG', positive(row.liquidationLowerBound)], ['SHORT', positive(row.liquidationUpperBound)]];
  }
  return [[row.side, ['LONG', 'SHORT'].includes(row.side) ? positive(row.liquidationPrice) : null]];
}

export async function assessPionexLiquidation(snapshot, {fetchImpl = fetch, now = Date.now} = {}) {
  const feed = snapshot?.walletBotRisk;
  const bots = Array.isArray(feed?.bots) ? feed.bots : [];
  const positions = Array.isArray(snapshot?.futuresPositions) ? snapshot.futuresPositions : [];
  const marks = bots.length ? await loadMarks(fetchImpl, now) : new Map();
  const checked = now();
  const details = new Map();
  for (const envelope of snapshot?.walletBotProbe?.details ?? []) {
    const id = envelope?.wallet?.buOrderId;
    if (id) details.set(id, details.has(id) ? null : envelope);
  }
  const alerts = [], assessedKeys = [];
  let checkedCount = 0;
  let unknownCount = Math.max(0, (feed?.apiRows ?? 0) - bots.length) +
    (snapshot?.futuresPositionOmittedCount ?? 0);

  function assess(row, kind, id, mark) {
    const bounds = boundaries(row);
    let known = 0, nearest = null;
    if (id && positive(mark)) {
      for (const [direction, liq] of bounds) {
        if (!liq) continue;
        const sign = direction === 'LONG' ? 1 : -1;
        const distancePct = Number((sign * (mark - liq) / mark * 100).toPrecision(14));
        if (!Number.isFinite(distancePct)) continue;
        known++;
        if (nearest === null || distancePct < nearest.distancePct) {
          nearest = {kind, id, symbol: row.symbol, side: row.side, direction, markPrice: mark,
            liquidationPrice: liq, distancePct};
        }
      }
    }
    if (nearest && nearest.distancePct < THRESHOLD) alerts.push(nearest);
    if (known === bounds.length) {
      checkedCount++;
      assessedKeys.push(kind + ':' + id);
    } else unknownCount++;
  }

  const accountFresh = fresh(snapshot?.snapshotAt, checked);
  const botFresh = accountFresh && fresh(feed?.snapshotAt, checked);
  for (const bot of bots) {
    const id = bot.botOrderId;
    assess(bot, 'bot', id, botFresh ? botMark(bot, details.get(id), marks) : null);
  }
  const positionIds = new Set(), duplicateIds = new Set();
  for (const {positionId} of positions) {
    if (positionIds.has(positionId)) duplicateIds.add(positionId);
    positionIds.add(positionId);
  }
  const positionsFresh = accountFresh && fresh(snapshot?.positionsObservedAt, checked);
  for (const row of positions) {
    assess(row, 'position', row.positionId, positionsFresh && !duplicateIds.has(row.positionId) ? positive(row.markPrice) : null);
  }
  const emptyFeed = feed?.apiRows === 0 && bots.length === 0;
  const coverageComplete = unknownCount === 0 && botFresh && positionsFresh &&
    snapshot?.walletStatus === 'OK' && feed?.paginationComplete === true &&
    feed?.supportedScope?.exclusionsVerified === true && feed.supportedScope.identityComplete === true &&
    (emptyFeed || feed?.detailsComplete === true) && snapshot?.futuresPositionsComplete === true;
  alerts.sort((a,b) => a.distancePct - b.distancePct);
  const status = alerts.length ? (coverageComplete ? 'ALERT' : 'ALERT_PARTIAL')
    : (coverageComplete ? 'OK' : 'PARTIAL');
  return {checkedAt: new Date(checked).toISOString(), status, thresholdPct: THRESHOLD,
    coverageComplete, alerts, assessedKeys, checkedCount, unknownCount};
}

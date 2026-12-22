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

function botMark(bot, envelope, marks, positions, checked) {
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
  const data = detail.buOrderData ?? {};
  const pair = base + '_' + quote + '_PERP';
  const positionId = data.positionId ?? detail.positionId;
  const linked = typeof positionId === 'string' && positionId ? positions.get(positionId) : null;
  const declared = [data.symbol, detail.symbol, data.contractSymbol, detail.contractSymbol, linked?.symbol]
    .filter(symbol => typeof symbol === 'string' && /^[A-Z0-9]+_[A-Z0-9]+_PERP$/.test(symbol));
  const names = new Set(declared);
  if (names.size > 1) return null;
  const instrument = declared[0] ?? pair;
  // Some inverse envelopes use USD as a display unit. Only explicit evidence
  // on this order (or its own position ID) may identify a USDT contract.
  const legacyInverse = inverse && base === 'USD' && instrument === 'USDT_' + quote + '_PERP';
  if (instrument !== pair && !legacyInverse) return null;
  let mark = marks.get(instrument);
  if (!mark && linked?.symbol === instrument) mark = positive(linked.markPrice);
  if (!mark && fresh(data.markPriceUpdateTime, checked)) mark = positive(data.markPrice);
  return mark ? (inverse ? 1 / mark : mark) : null;
}

function boundaries(row) {
  if (row.side === 'NEUTRAL') {
    return [['LONG', positive(row.liquidationLowerBound)], ['SHORT', positive(row.liquidationUpperBound)]];
  }
  return [[row.side, ['LONG', 'SHORT'].includes(row.side) ? positive(row.liquidationPrice) : null]];
}

// Keep Lite out of the grid PnL model. Only use venue fields from this read.
// A matching account position is already assessed once, in its native units.
function liteEvidence(row, envelope, accounts, marks, checked) {
  const id = row.buOrderId;
  const detail = envelope?.detail;
  if (!id || envelope === null || (detail && (detail.buOrderType !== 'futures_lite' ||
      detail.buOrderId !== id || envelope.wallet.buOrderType !== 'futures_lite')))
    return {reason:'LITE_ID'};
  if (detail && !fresh(envelope.observedAt,checked)) return {reason:'TIME'};
  if (row.liteConflict) return {reason:'LITE_ID'};
  if (row.liteOrder && !fresh(row.liteOrder.observedAt,checked)) return {reason:'TIME'};
  const nested = [detail?.buOrderData,row.liteNested,row.liteOrder?.nested].filter(Boolean);
  if (nested.some(n=>(n.buOrderId != null && n.buOrderId !== id) ||
      (n.buOrderType != null && n.buOrderType !== 'futures_lite'))) return {reason:'LITE_ID'};
  if(row.liteAccount && (!fresh(row.liteAccount.observedAt,checked)||!fresh(row.liteAccount.markPriceUpdateTime,checked)))return {reason:'TIME'};
  const sources = [row.liteRisk,row.liteAccount,detail,row.liteOrder?.fields,...nested].filter(Boolean);
  if (sources.some(s=>s.status!=null && String(s.status).toLowerCase()!=='running')) return {reason:'LITE_ID'};
  const fields = (...names) => sources.flatMap(source => names.map(name => source[name]))
    .filter(x => x != null && x !== '');
  const ids = new Set(fields('positionId'));
  const [pid] = ids;
  if (ids.size > 1 || (ids.size && (typeof pid !== 'string' || !pid.trim()))) return {reason:'LITE_ID'};
  const linked = pid && accounts.get(pid);
  const symbols = new Set(fields('symbol','contractSymbol'));
  const sides = new Set(fields('positionSide','positionDirection').map(v=>String(v).toUpperCase()));
  if (linked) {
    symbols.add(linked.symbol);
    sides.add(linked.side);
  }
  const [symbol] = symbols, [side] = sides;
  if (symbols.size !== 1 || typeof symbol !== 'string' || !/^[A-Z0-9]+_[A-Z0-9]+_PERP$/.test(symbol))
    return {reason:'LITE_SYMBOL'};
  if (sides.size !== 1 || !['LONG','SHORT'].includes(side)) return {reason:'LITE_SIDE'};
  const prices = new Set(fields('liquidationPrice').map(positive));
  if (linked) prices.add(positive(linked.liquidationPrice));
  const [liquidationPrice] = prices;
  if (!liquidationPrice || prices.size !== 1) return {reason:'LITE_BOUND'};
  if (linked) return {pid};
  if (pid && accounts.has(pid)) return {reason:'LITE_ID'};
  const native = sources.filter(s=>fresh(s.markPriceUpdateTime,checked))
    .map(s=>positive(s.markPrice)).filter(Boolean);
  const mark = marks.get(symbol) ?? (new Set(native).size===1 ? native[0] : null);
  if (!mark) return {reason:'LITE_MARK'};
  return {bot:{symbol,side,liquidationPrice},mark,pid};
}

export async function assessPionexLiquidation(snapshot, {fetchImpl = fetch, now = Date.now, onMarks} = {}) {
  const feed = snapshot?.walletBotRisk;
  const bots = Array.isArray(feed?.bots) ? feed.bots : [];
  const positions = Array.isArray(snapshot?.futuresPositions) ? snapshot.futuresPositions : [];
  const liteRows = (snapshot?.wallet?.botEntries ?? []).filter(r=>r?.buOrderType==='futures_lite');
  const marks = bots.length || liteRows.length ? await loadMarks(fetchImpl, now) : new Map();
  onMarks?.(marks);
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

  // One primary reason per unassessed row. No order IDs or raw venue data.
  const unknownReasons = {};
  function record(reason, count = 1) {
    if (Number.isSafeInteger(count) && count > 0)
      unknownReasons[reason] = (unknownReasons[reason] ?? 0) + count;
  }
  const omitted = Math.max(0, (feed?.apiRows ?? 0) - bots.length);
  const scope = feed?.supportedScope;
  const lite = (scope?.exclusionsVerified === true || liteRows.length===scope?.excludedRows) && Number.isSafeInteger(scope?.excludedRows) &&
    scope.excludedRows >= 0 && scope.excludedRows <= omitted ? scope.excludedRows : 0;

  record('BOT_OMITTED', omitted - lite);
  record('POSITION_OMITTED', snapshot?.futuresPositionOmittedCount ?? 0);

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
    } else {
      unknownCount++;
      const current = kind === 'bot' ? botFresh : positionsFresh;
      if (!current) record('TIME');
      else if (!id) record('IDENTITY');
      else if (!positive(mark)) record(kind === 'bot' ? 'BOT_MARK' : 'POSITION_MARK');
      else if (!['LONG','SHORT','NEUTRAL'].includes(row.side)) record('SIDE');
      else if (bounds.some(([, value]) => !value)) record('BOUNDARY');
      else record('DISTANCE');
    }
  }

  const accountFresh = fresh(snapshot?.snapshotAt, checked);
  const botFresh = accountFresh && fresh(feed?.snapshotAt, checked);
  const positionsFresh = accountFresh && fresh(snapshot?.positionsObservedAt, checked);
  const accountMarks = new Map(), positionIds = new Set();
  for (const row of positions) {
    const id = row.positionId;
    accountMarks.set(id, positionsFresh && !positionIds.has(id) ? row : null);
    positionIds.add(id);
  }
  for (const bot of bots) {
    const id = bot.botOrderId;
    assess(bot, 'bot', id, botFresh ? botMark(bot, details.get(id), marks, accountMarks, checked) : null);
  }
  for (const row of positions) {
    assess(row, 'position', row.positionId, accountMarks.get(row.positionId) ? positive(row.markPrice) : null);
  }
  const liteCoverage = {total:lite, checked:0, linked:0};
  if (lite && liteRows.length === lite) {
    const evidence = liteRows.map(row=>liteEvidence(row,details.get(row.buOrderId),accountMarks,marks,checked));
    for (const [i,row] of liteRows.entries()) {
      const id=row.buOrderId, item=evidence[i];
      if (!botFresh || !fresh(snapshot.walletObservedAt,checked)) { record('TIME'); continue; }
      if (snapshot.walletBotProbe?.failures?.some(f=>f.reason==='duplicate_id' && f.buOrderId===id) ||
          liteRows.filter(x=>x.buOrderId===id).length!==1 || bots.some(x=>x.botOrderId===id) ||
          (item.pid && evidence.filter(x=>x.pid===item.pid).length!==1)) { record('LITE_ID'); continue; }
      if (item.reason) { record(item.reason); continue; }
      if (item.bot) {
        const before=checkedCount;
        unknownCount--;
        assess(item.bot,'bot',id,item.mark);
        if (checkedCount>before) liteCoverage.checked++;
      } else if (assessedKeys.includes('position:'+item.pid)) {
        liteCoverage.checked++;
        liteCoverage.linked++;
        assessedKeys.push('linkedLite:'+id);
        unknownCount--;
      } else record('LITE_ID');
    }
  } else record('FUTURES_LITE',lite);
  const liteOnly = lite>0 && feed.apiRows===lite && bots.length===0 && liteCoverage.checked===lite;
  const emptyFeed = feed?.apiRows === 0 && bots.length === 0;
  const coverageComplete = unknownCount === 0 && botFresh && positionsFresh &&
    snapshot?.walletStatus === 'OK' && feed?.paginationComplete === true &&
    feed?.supportedScope?.exclusionsVerified === true && feed.supportedScope.identityComplete === true &&
    (emptyFeed || liteOnly || feed?.detailsComplete === true) && snapshot?.futuresPositionsComplete === true;
  alerts.sort((a,b) => a.distancePct - b.distancePct);
  const status = alerts.length ? (coverageComplete ? 'ALERT' : 'ALERT_PARTIAL')
    : (coverageComplete ? 'OK' : 'PARTIAL');
  return {checkedAt: new Date(checked).toISOString(), status, thresholdPct: THRESHOLD,
    coverageComplete, liteCoverage, alerts, assessedKeys, checkedCount, unknownCount, unknownReasons};
}

const SOURCE = 'https://api.github.com/repos/Achi1984/meridian/contents/spot-discovery-first-sample.json?ref=paper-dashboard-data';
const MAX_BYTES = 64_000;
const TIMEOUT_MS = 5_000;
const MAX_ACTIVE = 4;
let active = 0;

const object = value => value && typeof value === 'object' && !Array.isArray(value);
const string = value => typeof value === 'string' && value.length > 0 &&
  value.length <= 256 && !/[\x00-\x1f\x7f]/.test(value) ? value : null;
const stamp = value => Number.isSafeInteger(value) && value > 0 &&
  value <= 8640000000000000 ? value : null;
const date = value => typeof value === 'string' && value.length <= 40 &&
  Number.isFinite(Date.parse(value)) ? value : null;

function assessment(value, previous, observedMs) {
  if (!object(value) || !string(value.status)) return null;
  const identity = object(value.assetIdentity) ? value.assetIdentity : {};
  const route = object(value.route) ? {
    exchange: string(value.route.exchange), symbol: string(value.route.symbol)
  } : null;
  const decision = object(value.decision) ? {
    status: string(value.decision.status),
    rawMatch: typeof value.decision.rawMatch === 'boolean' ? value.decision.rawMatch : null
  } : null;
  let firstAvailable = null;
  if (previous && object(value.firstAvailable)) {
    firstAvailable = {
      commit: /^[a-f0-9]{40}$/.test(value.firstAvailable.commit || '') ? value.firstAvailable.commit : null,
      availableAtMs: stamp(value.firstAvailable.availableAtMs),
      observedAtMs: stamp(value.firstAvailable.observedAtMs)
    };
  }
  const receiptCheckedAtMs = previous ? stamp(value.receiptCheckedAtMs) : null;
  if (previous && value.status === 'confirmed' &&
      (!string(identity.id) || !string(identity.symbol) ||
       !Number.isSafeInteger(value.rank) || value.rank < 101 || value.rank > 1000 ||
       value.rankBand !== (value.rank <= 500 ? '101-500' : '501-1000') ||
       !date(value.rankObservedAt) || !route?.exchange || !route.symbol || !stamp(value.barEndMs) ||
       !firstAvailable?.commit || !firstAvailable.availableAtMs ||
       !firstAvailable.observedAtMs || !receiptCheckedAtMs ||
       Date.parse(value.rankObservedAt) > firstAvailable.observedAtMs ||
       value.barEndMs > firstAvailable.observedAtMs ||
       firstAvailable.observedAtMs > firstAvailable.availableAtMs ||
       firstAvailable.availableAtMs > receiptCheckedAtMs || receiptCheckedAtMs > observedMs ||
       decision?.status !== 'candidate' || decision.rawMatch !== true)) return null;
  return {
    status: string(value.status),
    evidenceStatus: string(value.evidenceStatus),
    assetIdentity: {id: string(identity.id), symbol: string(identity.symbol)},
    rank: Number.isSafeInteger(value.rank) && value.rank > 0 ? value.rank : null,
    rankObservedAt: date(value.rankObservedAt),
    rankBand: string(value.rankBand),
    route,
    barEndMs: stamp(value.barEndMs),
    decision,
    ...(previous ? {firstAvailable, receiptCheckedAtMs} : {})
  };
}

export function projectFirstSample(value) {
  if (!object(value) || value.protocol !== 'sampled-first-sample-v1' ||
      value.mode !== 'observe_only' || !date(value.observedAt)) return null;
  const current = assessment(value.assessment, false, Date.parse(value.observedAt));
  if (!current) return null;
  return {
    protocol: value.protocol,
    mode: value.mode,
    observedAt: value.observedAt,
    assessment: current,
    previousAssessment: assessment(value.previousAssessment, true, Date.parse(value.observedAt))
  };
}

async function readSource(fetchImpl, signal) {
  const response = await fetchImpl(SOURCE, {
    method: 'GET', redirect: 'error', credentials: 'omit', cache: 'no-store',
    headers: {accept: 'application/vnd.github.raw+json'}, signal
  });
  if (response.status === 404) return null;
  if (!response.ok) throw Error('upstream');
  const length = response.headers?.get('content-length');
  if (length != null && (!/^\d+$/.test(length) || Number(length) > MAX_BYTES)) throw Error('size');
  const reader = response.body?.getReader();
  if (!reader) throw Error('body');
  const cancel = () => { try { Promise.resolve(reader.cancel()).catch(() => {}); } catch {} };
  signal.addEventListener('abort', cancel, {once: true});
  try {
    const decoder = new TextDecoder('utf-8', {fatal: true});
    let size = 0, text = '';
    while (true) {
      if (signal.aborted) throw Error('aborted');
      const {done, value} = await reader.read();
      if (signal.aborted) throw Error('aborted');
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BYTES) throw Error('size');
      text += decoder.decode(value, {stream: true});
    }
    text += decoder.decode();
    try { return projectFirstSample(JSON.parse(text)); } catch { return null; }
  } finally {
    signal.removeEventListener('abort', cancel);
    cancel();
    try { reader.releaseLock(); } catch {}
  }
}

export async function readSpotDiscoveryFirstSample({fetchImpl = globalThis.fetch,
  timeoutMs = TIMEOUT_MS} = {}) {
  if (active >= MAX_ACTIVE) throw Error('busy');
  active++;
  const controller = new AbortController();
  let timer;
  const deadline = new Promise((_, reject) => {
    timer = setTimeout(() => { controller.abort(); reject(Error('timeout')); }, timeoutMs);
  });
  const work = Promise.resolve().then(() => readSource(fetchImpl, controller.signal))
    .finally(() => { active--; });
  try { return await Promise.race([work, deadline]); }
  finally { clearTimeout(timer); controller.abort(); }
}

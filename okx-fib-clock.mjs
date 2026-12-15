const quarter = 15 * 60_000;
const minute = 60_000;
const workflows = 'https://api.github.com/repos/Achi1984/meridian/actions/workflows/';
const fibonacci = {workflow: 'okx-fib-demo', key: 'okx_fib_clock', period: quarter, offset: 0};
export const companionSchedules = [
  ['spot-discovery', 5, 0],
  ['wallet-paper', 20, 2],
  ['btc-grid-paper', 15, 7],
  ['btc-compound-paper', 60, 8],
  ['okx-short-filter', 60, 17],
  ['okx-rejection-paper', 240, 12]
].map(([workflow, minutes, offset]) => ({
  workflow, key: 'strategy_clock_' + workflow, period: minutes * minute, offset: offset * minute
}));

export function createFibClock({db, token, enabled = true, now = Date.now, request = fetch, schedule = fibonacci}) {
  const status = {state: enabled ? (db && token ? 'waiting' : 'unconfigured') : 'disabled', closeMs: null};
  let busy = false;
  let handled = -1;
  const discovery = schedule.workflow === 'spot-discovery';

  async function tick() {
    if (!enabled || !db || !token || busy) return;
    const time = now();
    const slot = Math.floor((time - schedule.offset) / schedule.period) * schedule.period + schedule.offset;
    const age = time - slot;
    if (slot <= handled || age < 45_000 || age >= 5 * 60_000) return;
    busy = true;
    let failure = schedule === fibonacci ? "database_unavailable" : "lookup_unavailable";
    try {
      if (schedule !== fibonacci) {
        // Give the native trigger a chance to deliver before requesting a fallback.
        const runsUrl = new URL(workflows + schedule.workflow + '.yml/runs');
        runsUrl.search = new URLSearchParams({branch: 'main', created: '>=' + new Date(slot).toISOString(), per_page: '100'});
        const recent = await request(runsUrl, {redirect: 'error', signal: AbortSignal.timeout(10_000),
          headers: {Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json'}});
        if (!recent.ok) {
          status.state = 'lookup_http_' + recent.status;
          return;
        }
        const {workflow_runs} = await recent.json();
        const eligibleRuns = discovery ? workflow_runs.filter(run =>
          run.head_branch === 'main' && ['schedule', 'workflow_dispatch'].includes(run.event)) : workflow_runs;
        if (eligibleRuns.some(run => run.status !== 'completed' || run.conclusion === 'success')) {
          status.state = 'run_observed';
          status.closeMs = handled = slot;
          return;
        }
      }
      failure = "database_unavailable";
      // One atomic claim per close, including across restarts and overlapping replicas.
      const claimed = await db.query(
        `INSERT INTO meridian_state(key, value, updated_at)
         VALUES ($2, to_jsonb($1::bigint), now())
         ON CONFLICT (key) DO UPDATE SET value = excluded.value, updated_at = now()
         WHERE meridian_state.value::text::bigint < $1::bigint RETURNING key`, [slot, schedule.key]);
      handled = slot;
      status.closeMs = slot;
      if (!claimed.rowCount) {
        status.state = 'already_claimed';
        return;
      }
      const response = await request(workflows + schedule.workflow + '.yml/dispatches', {
        method: 'POST', redirect: 'error', signal: AbortSignal.timeout(10_000),
        headers: {Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json',
          'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2022-11-28'},
        body: JSON.stringify(discovery ? {ref: 'main', inputs: {slot_ms: String(slot)}} : {ref: 'main'})
      });
      status.state = response.ok ? 'accepted' : 'github_http_' + response.status;
    } catch {
      status.state = handled === slot ? 'dispatch_unconfirmed' : failure;
    } finally {
      busy = false;
    }
  }
  return {status, tick};
}

const quarter = 15 * 60_000;
const endpoint = 'https://api.github.com/repos/Achi1984/meridian/actions/workflows/okx-fib-demo.yml/dispatches';

export function createFibClock({db, token, enabled = true, now = Date.now, request = fetch}) {
  const status = {state: enabled ? (db && token ? 'waiting' : 'unconfigured') : 'disabled', closeMs: null};
  let busy = false;
  let handled = -1;

  async function tick() {
    if (!enabled || !db || !token || busy) return;
    const time = now();
    const slot = Math.floor(time / quarter) * quarter;
    const age = time - slot;
    if (slot <= handled || age < 45_000 || age >= 5 * 60_000) return;
    busy = true;
    try {
      // One atomic claim per close, including across restarts and overlapping replicas.
      const claimed = await db.query(
        `INSERT INTO meridian_state(key, value, updated_at)
         VALUES ('okx_fib_clock', to_jsonb($1::bigint), now())
         ON CONFLICT (key) DO UPDATE SET value = excluded.value, updated_at = now()
         WHERE meridian_state.value::text::bigint < $1::bigint RETURNING key`, [slot]);
      handled = slot;
      status.closeMs = slot;
      if (!claimed.rowCount) {
        status.state = 'already_claimed';
        return;
      }
      const response = await request(endpoint, {
        method: 'POST', redirect: 'error', signal: AbortSignal.timeout(10_000),
        headers: {Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json',
          'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2022-11-28'},
        body: JSON.stringify({ref: 'main'})
      });
      status.state = response.ok ? 'accepted' : 'github_http_' + response.status;
    } catch {
      status.state = handled === slot ? 'dispatch_unconfirmed' : 'database_unavailable';
    } finally {
      busy = false;
    }
  }
  return {status, tick};
}

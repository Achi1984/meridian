import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import {createServer} from 'node:net';
import {projectFirstSample, readSpotDiscoveryFirstSample} from '../spot-discovery-first-sample-gateway.mjs';

const observedAt = '2026-12-03T05:30:00Z';
const observation = Date.parse(observedAt);
function fixture() {
  const assessment = {
    status:'provisional', evidenceStatus:'A candidate awaits a receipt.',
    assetIdentity:{id:'coin-id',symbol:'COIN'}, rank:321, rankObservedAt:observedAt,
    rankBand:'101-500', route:{exchange:'okx',symbol:'COIN-USDT'},
    barEndMs:observation - 300000, decision:{status:'candidate',rawMatch:true}
  };
  return {
    protocol:'sampled-first-sample-v1', mode:'observe_only', observedAt,
    assessment, previousAssessment:{
      ...assessment, status:'confirmed',
      rankObservedAt:'2026-12-03T05:24:59Z',
      firstAvailable:{commit:'a'.repeat(40), observedAtMs:observation-300000,
        availableAtMs:observation-299000}, receiptCheckedAtMs:observation
    }
  };
}
const response = (body, options) => new Response(body, options);

test('projects only bounded documented fields including prior confirmed receipt', async () => {
  const value = fixture();
  value.unwanted = 'private';
  value.assessment.unwanted = 'private';
  let request;
  const result = await readSpotDiscoveryFirstSample({fetchImpl:async (...args) => {
    request = args;
    return response(JSON.stringify(value));
  }});
  assert.equal(request[0], 'https://api.github.com/repos/Achi1984/meridian/contents/spot-discovery-first-sample.json?ref=paper-dashboard-data');
  assert.equal(request[1].credentials, 'omit');
  assert.equal(request[1].redirect, 'error');
  assert.equal(result.assessment.rank, 321);
  assert.equal(result.previousAssessment.status, 'confirmed');
  assert.equal(result.previousAssessment.firstAvailable.availableAtMs, observation-299000);
  assert.equal(result.unwanted, undefined);
  assert.equal(result.assessment.unwanted, undefined);
});

test('missing, corrupt and legacy data fail closed without inventing fields', async () => {
  assert.equal(await readSpotDiscoveryFirstSample({fetchImpl:async () => response('', {status:404})}), null);
  assert.equal(await readSpotDiscoveryFirstSample({fetchImpl:async () => response('{')}), null);
  assert.equal(projectFirstSample({observedAt, assessment:{status:'no_match'}}), null);
  const value = fixture();
  value.assessment.rank = 0;
  value.assessment.assetIdentity.symbol = 'x'.repeat(257);
  value.assessment.barEndMs = null;
  value.previousAssessment.firstAvailable.availableAtMs = observation+1;
  const projected = projectFirstSample(value);
  assert.equal(projected.assessment.rank, null);
  assert.equal(projected.assessment.assetIdentity.symbol, null);
  assert.equal(projected.assessment.barEndMs, null);
  assert.equal(projected.previousAssessment, null);
  value.assessment = null;
  assert.equal(projectFirstSample(value), null);
});

test('confirmation requires intact rank, route and candle evidence', () => {
  for (const change of [
    x => { x.rank = null; }, x => { x.rankBand = '501-1000'; },
    x => { x.route = null; }, x => { x.barEndMs = null; },
    x => { x.rankObservedAt = null; }, x => { x.assetIdentity.symbol = null; },
    x => { x.decision.rawMatch = false; }
  ]) {
    const value = fixture();
    change(value.previousAssessment);
    assert.equal(projectFirstSample(value).previousAssessment, null);
  }
});

test('accepts different current statuses without converting them into warnings', () => {
  for (const status of ['no_sample','gaps','insufficient_evidence','no_match','provisional',
    'cooldown','unknown_prior_cooldown','ambiguous_identity','duplicate','unavailable']) {
    const value = fixture();
    value.assessment.status = status;
    value.previousAssessment = null;
    assert.equal(projectFirstSample(value).assessment.status, status);
  }
});

test('caps bytes both by header and streamed content; upstream errors and timeout fail', async () => {
  await assert.rejects(readSpotDiscoveryFirstSample({
    fetchImpl:async () => response('{}', {headers:{'content-length':'64001'}})
  }));
  await assert.rejects(readSpotDiscoveryFirstSample({
    fetchImpl:async () => response('x'.repeat(64001))
  }));
  await assert.rejects(readSpotDiscoveryFirstSample({
    fetchImpl:async () => response('', {status:503})
  }));
  await assert.rejects(readSpotDiscoveryFirstSample({
    fetchImpl:(_url,{signal}) => new Promise((_, reject) =>
      signal.addEventListener('abort', () => reject(Error('aborted')), {once:true})),
    timeoutMs:10
  }));
});

test('route is behind the standard bearer check and rejects non-GET and query parameters', () => {
  const gateway = readFileSync(new URL('../server-gateway.js', import.meta.url), 'utf8');
  const auth = gateway.indexOf('if(isProtected(u.pathname)&&!authorizedRead(req))');
  const route = gateway.indexOf('u.pathname==="/api/private/spot-discovery-first-sample"');
  assert.ok(auth >= 0 && route > auth);
  const body = gateway.slice(route, gateway.indexOf('u.pathname==="/api/private/paper-execution-audit-v2"', route));
  assert.match(body, /req\.method!=="GET"/);
  assert.match(body, /if\(u\.search\)/);
  assert.match(body, /private:true,firstSample/);
  assert.doesNotMatch(body, /outcome/i);
});

test('real gateway HTTP route authenticates before fetching and returns only projected sidecar', {timeout:15000}, async t => {
  const listener = createServer();
  await new Promise((resolve, reject) => {
    listener.once('error', reject);
    listener.listen(0, '127.0.0.1', resolve);
  });
  const port = listener.address().port;
  await new Promise((resolve, reject) => listener.close(error => error ? reject(error) : resolve()));

  const sidecar = fixture();
  sidecar.offlineOutcomes = {mustNotLeak:true};
  const preload = `globalThis.fetch = async (url, options) => {
    if (url !== ${JSON.stringify('https://api.github.com/repos/Achi1984/meridian/contents/spot-discovery-first-sample.json?ref=paper-dashboard-data')} ||
        options.headers.authorization || options.credentials !== 'omit') throw Error('unexpected upstream');
    console.log('SIDECAR_FETCH');
    return new Response(${JSON.stringify(JSON.stringify(sidecar))});
  };`;
  const token = 'http-test-reader';
  const child = spawn(process.execPath, ['--import',
    `data:text/javascript,${encodeURIComponent(preload)}`, 'server-gateway.js'], {
    env: {...process.env, PORT:String(port), DATABASE_URL:'',
      MERIDIAN_READ_TOKEN_SHA256:createHash('sha256').update(token).digest('hex'),
      MERIDIAN_OKX_FIB_CLOCK_ENABLED:'false', MERIDIAN_STRATEGY_CLOCK_ENABLED:'false'},
    stdio:['ignore','pipe','pipe']
  });
  t.after(() => child.kill());
  let output = '';
  child.stdout.on('data', chunk => { output += chunk; });
  child.stderr.on('data', chunk => { output += chunk; });
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Error('gateway did not start: '+output)), 8000);
    const ready = chunk => {
      if (String(chunk).includes('[GATEWAY] MERIDIAN')) {
        clearTimeout(timer);
        child.stdout.off('data', ready);
        resolve();
      }
    };
    child.stdout.on('data', ready);
    child.once('exit', code => { clearTimeout(timer); reject(Error('gateway exited: '+code+' '+output)); });
  });
  const endpoint = `http://127.0.0.1:${port}/api/private/spot-discovery-first-sample`;
  for (const authorization of [undefined, '******']) {
    const result = await fetch(endpoint, {headers:authorization ? {authorization} : {}});
    assert.equal(result.status, 401);
    assert.deepEqual(await result.json(), {error:'read_token_required'});
  }
  assert.doesNotMatch(output, /SIDECAR_FETCH/);
  const headers = {authorization:'Bearer '+token};
  const result = await fetch(endpoint, {headers});
  assert.equal(result.status, 200);
  assert.equal(result.headers.get('cache-control'), 'no-store');
  const payload = await result.json();
  assert.equal(payload.private, true);
  assert.equal(payload.firstSample.assessment.status, 'provisional');
  assert.equal(payload.firstSample.previousAssessment.status, 'confirmed');
  assert.equal(payload.firstSample.offlineOutcomes, undefined);
  assert.deepEqual(Object.keys(payload).sort(), ['firstSample','private']);
  assert.equal((await fetch(endpoint+'?extra=1', {headers})).status, 400);
  assert.equal((await fetch(endpoint, {method:'POST', headers})).status, 405);
});

import assert from 'node:assert/strict';

export const pilotEndpoint = 'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/paper-advisor';

export const pilotStatusEndpoint = 'https://api.github.com/repos/Achi1984/meridian/actions/workflows/solana-meme-paper-bot.yml/runs?branch=main&per_page=5';

export const top100Endpoint='https://api.github.com/repos/Achi1984/meridian/contents/top100-45678525838.json?ref=paper-dashboard-data';
export const followupEndpoints = [
  'https://api.github.com/repos/Achi1984/meridian/actions/runs?branch=paper%2Ftop100-confirmation-20261127&event=push&per_page=20',
  'https://api.github.com/repos/Achi1984/meridian/contents/top100-followup-46069348362.json?ref=paper-dashboard-data'
];
export const strategyStatusEndpoints = ['solana-scanner-live', 'okx-filter-demo', 'okx-rejection-paper', 'fib-demo', 'btc-grid-paper', 'btc-compound-paper', 'btc-funding-carry', 'short-radar', 'fib-swing-paper', 'btc-scalp-paper', 'wallet-paper', 'btc-macd-forward', 'fib-confirmation-forward', 'btc-macd-trend-paper', 'btc-hybrid-short-exception', 'btc-entry-quartile-forward', 'cubrik-demo-ledger', 'v4-funding-spread-stage-b', 'watchdog-status', 'meridian-forward', 'okx-demo-d2', 'meridian-forward-mt', 'meridian-forward-listing'].map(name =>
  'https://api.github.com/repos/Achi1984/meridian/contents/' + name + '.json?ref=paper-dashboard-data');
export const swingCheckpointEndpoint = 'https://api.github.com/repos/Achi1984/meridian/contents/studies/swing48/45624335706/state.json?ref=paper%2Fsecond-wave-48h-data';

export const pionexReadEndpoints=['dashboard','asset-watch','pionex-history?range=1w','command-history','scalpers'].map(path=>
  'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/'+path);

const fulfilledEvents = new WeakSet();

export async function servePilotFixture(call, event, payload) {
  const {method, headers, url} = event.request;
  const runStatus = url === pilotStatusEndpoint;
  const checkpoint = url === swingCheckpointEndpoint;
  const pionex=pionexReadEndpoints.includes(url);
  const followup = followupEndpoints.includes(url);
  const strategyStatus = strategyStatusEndpoints.includes(url);
  if (!strategyStatus && !followup && url!==top100Endpoint && !runStatus && !checkpoint && !pionex && url !== pilotEndpoint) return false;
  // The gate and workspace listeners can receive the same paused browser request.
  if (fulfilledEvents.has(event)) return true;
  fulfilledEvents.add(event);
  if (followup) payload = url === followupEndpoints[0] ? {workflow_runs:[]} : null;
  if (strategyStatus && url === strategyStatusEndpoints[6]) payload = {phase:"planned",asOf:Date.now(),accounts:Object.fromEntries(["always","filtered"].map(key=>[key,{pnl:0,equity:1000,quantity:0,settlementsHeld:0}]))};
  else if (strategyStatus) payload = url === strategyStatusEndpoints[0]
    ? {schema:1,asOf:Math.floor(Date.now()/1000),qualified:0,warnings:[],candidates:[],sampled:0}
    : {instrument:'BTC-USD_UM_XPERP-310328',asOf:new Date().toISOString(),sessions:{test:{state:'tracking',signal:'LONG',demoFilled:false}},
       observation:{flatStartSignal:'FLAT',decisionTs:Date.now()-1000}};
  if(url === strategyStatusEndpoints[12] || url === strategyStatusEndpoints[13]){
    const asOf=Date.now(), start=asOf-900000;
    payload=url===strategyStatusEndpoints[12]
      ? {asOf,start,end:start+28*86400000,study:'fib-confirmation-15m-v1',currency:'USD',status:'collecting',
        summary:{candidates:0,confirmed:0,paired:0,unresolved:0,skipped:0,immediateNetUSD:null,confirmedNetUSD:null}}
      : {asOf,start,end:start+56*86400000,study:'btc-macd-4h-trend-v1',phase:'collecting',observedBars:1,
        missedBars:0,completedIntervals:0,acceptedIntervals:0,unresolvedIntervals:0,controlNetBeforeFunding:0,filteredNetBeforeFunding:0};
  }
  if(url === strategyStatusEndpoints[11]){
    const asOf=Date.now();
    payload={asOf,lastObservationAt:asOf,mode:'forward',ordersPlaced:false,replayResultsIncluded:false,
      status:'collecting',rules:{forwardBars:672,funding:'excluded'},
      comparison:{modeled:{basis:'bar_open_proxy_not_observed_execution',crossover:{barCount:0},baseline:{barCount:0}},
        observed:{basis:'quote_observations',crossover:{fillCount:0,netPnl:null}}}};
  }
  if(url === strategyStatusEndpoints[10]) payload={phase:'running',asOf:Date.now(),copy:{balance:1000,positions:{},closed:0},confirmation:{balance:1000,decisions:{}}};
  if(url === strategyStatusEndpoints[9]) payload={phase:'running',asOf:Date.now(),balance:1000,closed:0,minutes:0};
  if(url === strategyStatusEndpoints[8]){
    const arm={closed:0,balances:{compound:1000,fixed:1000}};
    payload={phase:'running',asOf:Date.now(),arms:{fib:arm,pullback:arm}};
  }
  if(url === strategyStatusEndpoints[7]){
    const asOf=Date.now();
    payload={asOf,marketTrend:{closedAt:Math.floor(asOf/900000)*900000,
      daytrader:{signal:'neutral',closedCount:0,realizedBeforeFundingUSDT:0}}};
  }
  if(url === strategyStatusEndpoints[2]) payload={phase:'running',asOf:new Date().toISOString(),
    historyFilter:{open:0,closed:0,equity:1000},control:{open:0,closed:0,equity:1000}};
  if(url === strategyStatusEndpoints[3]) payload={asOf:Date.now(),paper:[],demo:[],
    frames:Object.fromEntries(['15m','30m','1H','4H'].map(frame=>[frame,{signal:'wait'}]))};
  if(url === strategyStatusEndpoints[4])payload={asOf:Date.now(),phase:'running',
    accounts:Object.fromEntries(['fixed','adaptive','model'].map(k=>[k,{equity:1000,fills:0,vsHold:0}]))};
  if(url === strategyStatusEndpoints[5]){
    const account={balance:1000,equity:1000,closed:0,drawdown:0};
    payload={phase:'running',asOf:Date.now(),bots:Object.fromEntries(['Long','Short'].map(
      side=>[side,{position:null,compound:account,fixed:account}]))};
  }
  if(pionex)payload=url.endsWith('/command-history')?{private:true,points:[]}:{};
  if (checkpoint) payload = {start:1000,lastTick:1600,candidates:{pool:{}},positions:{},cash:{fixed:1e9,runner:1e9}};
  if (runStatus) payload = {workflow_runs:[{id:55,run_number:5,status:'in_progress'}]};
  const preflight = method === 'OPTIONS';
  if (!preflight) {
    assert.equal(method, 'GET');
    const authorization = Object.entries(headers).find(([key]) => key.toLowerCase() === 'authorization');
    if (strategyStatus || followup || url===top100Endpoint || runStatus || checkpoint) assert.equal(authorization,undefined);
    else assert.match(authorization?.[1] || '', /^Bearer .+/);
  }
  await call('Fetch.fulfillRequest', {
    requestId: event.requestId,
    responseCode: preflight ? 204 : payload ? 200 : 503,
    ...(payload && !preflight ? {body:Buffer.from(JSON.stringify(payload)).toString('base64')} : {}),
    responseHeaders: [
      {name:'Access-Control-Allow-Origin', value:'*'},
      {name:'Access-Control-Allow-Methods', value:'GET'},
      {name:'Access-Control-Allow-Headers', value:'accept,authorization'},
      {name:'Cache-Control', value:'no-store'}
    ]
  });
  return true;
}

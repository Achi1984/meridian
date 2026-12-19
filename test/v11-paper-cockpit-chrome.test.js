import {pionexReadEndpoints} from './helpers/pilot-log-fixture.mjs';
import {strategyStatusEndpoints, servePilotFixture, pilotEndpoint, pilotStatusEndpoint, top100Endpoint, followupEndpoints, swingCheckpointEndpoint} from './helpers/pilot-log-fixture.mjs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {existsSync,mkdirSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {forwardCdpStartupRecoveryDiagnostic,withMobileChrome} from './helpers/v11-cdp.mjs';
import {unlockAppThroughGate,VERIFY_ENDPOINT} from './helpers/v11-app-access-browser.mjs';
import {startV11StaticServer} from './helpers/v11-static-server.mjs';
import {projectOperatorReport} from '../scripts/memecoin-paper/operator-report.mjs';
import {reportFixtures} from './fixtures/memecoin-paper-operator-report/scenarios.mjs';
import {PAPER_REPORT_ENVELOPE_SCHEMA} from '../scripts/memecoin-paper-report-bridge/index.mjs';
import {PAPER_REPORT_ENDPOINT} from '../v11/paper-cockpit-controller.js';
import {SPOT_PAPER_HOST8H_REPORT_ENDPOINT} from '../v11/spot-paper-host8h-controller.js';
import {SPOT_PAPER_PAIRED_REPORT_ENDPOINT} from '../v11/spot-paper-paired-report-connector.js';
import {SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT} from '../v11/spot-paper-paired-progress-connector.js';

const chrome=[process.env.CHROME_BIN,'/usr/bin/google-chrome','/usr/bin/chromium'].find(path=>path&&existsSync(path));
const DAYTRADER_ENDPOINT='https://api.github.com/repos/Achi1984/meridian/contents/short-radar.json?ref=paper-dashboard-data';
const sizes=[
  {width:320,height:568,mobile:true},{width:375,height:667,mobile:true},
  {width:390,height:844,mobile:true},{width:430,height:932,mobile:true},
  {width:1440,height:900,mobile:false}
];
const evidence=process.env.V11_PAPER_COCKPIT_EVIDENCE_DIR;
const PAPER_PASSWORD='synthetic-browser-gate-password';

function runFlaggedBrowserTest(name,timeout){
  const env={...process.env};delete env.NODE_TEST_CONTEXT;
  return spawnSync(process.execPath,['--experimental-websocket','--test',
    `--test-name-pattern=^${name}$`,fileURLToPath(import.meta.url)],
    {env,encoding:'utf8',timeout});
}

function assertNamedTestPassed(output,name){
  const result=output.split(/\r?\n/).map(line=>{
    const match=/^ok (\d+) - (.+?)(?:\s+# (.*))?$/.exec(line);
    if(!match||match[2]!==name)return null;
    return {ordinal:Number(match[1]),directive:match[3]};
  }).find(Boolean);
  assert.ok(result&&Number.isSafeInteger(result.ordinal)&&result.ordinal>0,
    `flagged child must report the named browser regression as a TAP success:\n${output}`);
  assert.doesNotMatch(result.directive||'',/^SKIP(?:\s|$)/,
    'the named browser regression must execute rather than skip');
}

async function interceptGeneratedPaperReport(call,report,localOrigin,beforeLocalRequest){
  const body=Buffer.from(JSON.stringify({
    schema:PAPER_REPORT_ENVELOPE_SCHEMA,runId:report.experiment.id,report
  })).toString('base64');
  let reads=0,host8hReads=0,pairedReads=0,pairedSettled=0;
  let progressReads=0,progressSettled=0,failure=null,verificationOwned=false;
  const asOf = new Date().toISOString();
  const daytraderAsOf=Date.now();
  const daytraderClosedAt=Math.floor(daytraderAsOf/900000)*900000;
  const daytrader={
    asOf:daytraderAsOf,
    marketTrend:{closedAt:daytraderClosedAt,daytrader:{
      signal:'long',closedCount:1,realizedBeforeFundingUSDT:1.75,trades:[],
      position:{side:'long',entry:100,stop:95,remaining:.5}
    }},
    daytraderDashboard:{
      day:'2026-12-03',realizedBeforeFundingUSDT:'1.25',
      openValuation:{at:daytraderClosedAt,pnlBeforeFundingUSDT:'0.4'},
      observedDrawdown:{status:'available',usdt:'0.65',valuationCount:4,
        unvaluedSnapshots:0,firstValuationAt:daytraderAsOf-40877,
        lastValuationAt:daytraderAsOf,largestGapMs:40877},
      tp1ForwardComparison:{
        status:'completed_trades',message:'Completed forward trades are available for reconciliation.',
        pairsBySide:{long:1,short:2},openUnresolved:{openPositions:1,excludedTrades:0},
        tp1ChangedExitPairs:2,paired:3,differenceUSDT:'0.125',
        differenceLabel:'full-at-TP1 variant minus reference',pnlBasis:'realized before funding',
        exclusions:{},sampleSpan:{from:daytraderClosedAt-3600000,to:daytraderClosedAt}
      }
    }
  };
  const cash = {cashEur:1000, btc:0, equityEur:1000, lives:1};
  const pilot = {
    report:{schema:'MERIDIAN_ADVISOR_V1', asOf, model:'test', apiCostEur:null,
      last:{at:asOf, action:'BUY', reason:'Testsignal', execution:'PAPER_BUY'},
      arms:{model:{cashEur:900, btc:0.0017, equityEur:998.81, lives:0.99881}, reference:cash, cash}},
    pilotAudit:{closedModelTrades:0, maxObservedDrawdownPct:0.119, modeledApiUsd:0.001,
      apiBudgetUsd:3, unresolvedReserveUsd:0}
  };
  pilot.decisions = [pilot.report.last, {at:new Date(Date.now()-600000).toISOString(),
    action:'HOLD', reason:'MARKET_UNAVAILABLE', execution:'HOLD'},
    {at:new Date(Date.now()-1200000).toISOString(), action:'HOLD', execution:'HOLD',
      reason:'Stundenbandbreite deckt die Handelskosten nicht.'},
    {at:new Date(Date.now()-1800000).toISOString(), action:'HOLD', execution:'HOLD',
      reason:'Aktuelles Orderbuch deckt die Gewinnschwelle im Stundenband nicht.'}];
  pilot.trades = [];
  const off=call.onEvent('Fetch.requestPaused',event=>{
    void (async()=>{
      if(verificationOwned&&(pionexReadEndpoints.includes(event.request.url)||followupEndpoints.includes(event.request.url)||strategyStatusEndpoints.includes(event.request.url)))return;
      if(event.request.url===DAYTRADER_ENDPOINT){
        await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:200,responseHeaders:[
          {name:'Access-Control-Allow-Origin',value:'*'},
          {name:'Content-Type',value:'application/json; charset=utf-8'},
          {name:'Cache-Control',value:'no-store'}],
        body:Buffer.from(JSON.stringify(daytrader)).toString('base64')});
        return;
      }
      if (await servePilotFixture(call, event, pilot)) return;
      if(new URL(event.request.url).origin===localOrigin){
        if(beforeLocalRequest)await beforeLocalRequest(event.request);
        await call('Fetch.continueRequest',{requestId:event.requestId});
        return;
      }
      if(verificationOwned&&event.request.url===VERIFY_ENDPOINT)return;
      if(![VERIFY_ENDPOINT,PAPER_REPORT_ENDPOINT,SPOT_PAPER_HOST8H_REPORT_ENDPOINT,
        SPOT_PAPER_PAIRED_REPORT_ENDPOINT,SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT,DAYTRADER_ENDPOINT]
        .includes(event.request.url)){
        failure=new Error('Unexpected external request blocked by Paper cockpit fixture ' + new URL(event.request.url).pathname);
        await call('Fetch.failRequest',{requestId:event.requestId,errorReason:'BlockedByClient'});
        return;
      }
      if(event.request.method==='OPTIONS'){
        await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:204,responseHeaders:[
          {name:'Access-Control-Allow-Origin',value:'*'},
          {name:'Access-Control-Allow-Methods',value:'GET'},
          {name:'Access-Control-Allow-Headers',value:'accept,authorization'},
          {name:'Access-Control-Max-Age',value:'0'}]});
        return;
      }
      assert.equal(event.request.method,'GET');
      if(event.request.url===SPOT_PAPER_HOST8H_REPORT_ENDPOINT){
        const authorization=Object.entries(event.request.headers||{})
          .find(([name])=>name.toLowerCase()==='authorization')?.[1];
        assert.equal(authorization,'Bearer '+PAPER_PASSWORD);
        host8hReads++;
        await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:503,responseHeaders:[
          {name:'Access-Control-Allow-Origin',value:'*'},
          {name:'Content-Type',value:'application/json; charset=utf-8'},
          {name:'Cache-Control',value:'no-store'}],
        body:Buffer.from(JSON.stringify({error:'host8h_transport_not_provisioned'})).toString('base64')});
        return;
      }
      if(event.request.url===SPOT_PAPER_PAIRED_REPORT_ENDPOINT){
        const authorization=Object.entries(event.request.headers||{})
          .find(([name])=>name.toLowerCase()==='authorization')?.[1];
        assert.equal(authorization,'Bearer '+PAPER_PASSWORD);
        pairedReads++;
        await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:404,responseHeaders:[
          {name:'Access-Control-Allow-Origin',value:'*'},
          {name:'Content-Type',value:'application/json; charset=utf-8'},
          {name:'Cache-Control',value:'no-store'}],
        body:Buffer.from(JSON.stringify({error:'spot_paper_paired_report_not_found'})).toString('base64')});
        pairedSettled++;
        return;
      }
      if(event.request.url===SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT){
        const authorization=Object.entries(event.request.headers||{})
          .find(([name])=>name.toLowerCase()==='authorization')?.[1];
        assert.equal(authorization,'Bearer '+PAPER_PASSWORD);
        progressReads++;
        await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:404,responseHeaders:[
          {name:'Access-Control-Allow-Origin',value:'*'},
          {name:'Content-Type',value:'application/json; charset=utf-8'},
          {name:'Cache-Control',value:'no-store'}],
        body:Buffer.from(JSON.stringify({error:'spot_paper_paired_progress_not_found'})).toString('base64')});
        progressSettled++;
        return;
      }
      const authorization=Object.entries(event.request.headers||{})
        .find(([name])=>name.toLowerCase()==='authorization')?.[1];
      assert.equal(authorization,'Bearer '+PAPER_PASSWORD);
      reads++;
      await call('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:200,responseHeaders:[
        {name:'Access-Control-Allow-Origin',value:'*'},
        {name:'Content-Type',value:'application/json; charset=utf-8'},
        {name:'Cache-Control',value:'no-store'}],body});
    })().catch(error=>{failure=error;});
  });
  await call('Fetch.enable',{patterns:[
    {urlPattern:PAPER_REPORT_ENDPOINT+'*',requestStage:'Request'},
    {urlPattern:SPOT_PAPER_HOST8H_REPORT_ENDPOINT+'*',requestStage:'Request'},
    {urlPattern:SPOT_PAPER_PAIRED_REPORT_ENDPOINT,requestStage:'Request'},
    {urlPattern:SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT,requestStage:'Request'},
    {urlPattern:'*',requestStage:'Request'}
  ]});
  return {
    setUsdRound(round){pilot.usdRound=round;},
    count:()=>reads,
    pairedCount:()=>pairedReads,
    pairedSettled:()=>pairedSettled,
    progressCount:()=>progressReads,
    progressSettled:()=>progressSettled,
    host8hCount:()=>host8hReads,
    assertHealthy(){if(failure)throw failure;},
    async unlockApp(){
      verificationOwned=true;
      try{await unlockAppThroughGate(call,{pilotFetchUrls:[...followupEndpoints,...strategyStatusEndpoints],additionalFetchUrls:[
        pilotEndpoint,pilotStatusEndpoint,top100Endpoint,swingCheckpointEndpoint,
        PAPER_REPORT_ENDPOINT,SPOT_PAPER_HOST8H_REPORT_ENDPOINT,
        SPOT_PAPER_PAIRED_REPORT_ENDPOINT,SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT
      ],blockOtherRequests:true});}
      finally{verificationOwned=false;}
    },
    async close(){off();await call('Fetch.disable');}
  };
}

test('M11 Paper cockpit demo is responsive and keyboard accessible at five widths',{timeout:240000},async()=>{
  if(typeof WebSocket!=='function'){
    const child=runFlaggedBrowserTest(
      'M11 Paper cockpit demo is responsive and keyboard accessible at five widths',235000);
    assert.equal(child.status,0,String(child.stdout).slice(-2500)+String(child.stderr).slice(-1000));
    forwardCdpStartupRecoveryDiagnostic(child.stdout);
    assertNamedTestPassed(child.stdout,
      'M11 Paper cockpit demo is responsive and keyboard accessible at five widths');
    const rows=child.stdout.split('\n').filter(line=>/^(?:# )?V11_PAPER_COCKPIT_SIZE /.test(line));
    assert.equal(rows.length,sizes.length);rows.forEach(row=>console.log(row));return;
  }
  assert.ok(chrome,'Chrome required; cockpit browser acceptance cannot be skipped');
  const hosted=await startV11StaticServer();
  try{
    for(const size of sizes){
      const metrics=await withMobileChrome(chrome,size.width,hosted.url,async call=>{
        const evaluate=async expression=>{
          const result=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
          assert.ok(!result.exceptionDetails,'browser expression exception: '+JSON.stringify(result.exceptionDetails));
          return result.result?.value;
        };
        const key=async(name,code,keyCode,modifiers=0)=>{
          const text=name==='Enter'?'\r':name===' '?' ':null;
          await call('Input.dispatchKeyEvent',{type:'keyDown',key:name,code,windowsVirtualKeyCode:keyCode,modifiers,
            ...(text===null?{}:{text,unmodifiedText:text})});
          await call('Input.dispatchKeyEvent',{type:'keyUp',key:name,code,windowsVirtualKeyCode:keyCode,modifiers});
        };
        await call('Emulation.setDeviceMetricsOverride',{width:size.width,height:size.height,
          deviceScaleFactor:1,mobile:size.mobile,screenWidth:size.width,screenHeight:size.height});
        await unlockAppThroughGate(call,{pilotFetchUrls:[...followupEndpoints,...strategyStatusEndpoints,swingCheckpointEndpoint,top100Endpoint,pilotStatusEndpoint]});
        const report=projectOperatorReport(reportFixtures.readOnlyCheckpoint());
        report.evidence.observedThrough=new Date(Date.now()-298000).toISOString();
        report.valuation.cashCents='90071992547409931234';
        const intercepted=await interceptGeneratedPaperReport(call,report,
          new URL(hosted.url).origin);
        await evaluate(`document.querySelector('#nav button[data-v="strategies"]').click()`);
        assert.equal(intercepted.count(),0,'unlock and navigation do not read a Paper report');
        for(let attempt=0;attempt<150&&intercepted.pairedCount()===0;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(intercepted.pairedCount(),1,
          'authenticated active Strategies entry performs exactly one paired read');
        for(let attempt=0;attempt<150&&intercepted.progressSettled()<1;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(intercepted.progressCount(),1,
          'authenticated active Strategies entry performs exactly one progress read');
        assert.equal(intercepted.progressSettled(),1,
          'the initial bounded progress response settles through its exact-route fixture');
        for(let attempt=0;attempt<150;attempt++){
          if(await evaluate(`document.querySelector('#overview-short-radar')?.textContent.includes('Tagesergebnis')`))break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        await evaluate(`document.querySelector('#overview-short-radar').open=true`);
        assert.match(await evaluate(`document.querySelector('#overview-short-radar').textContent`),
          /Tagesergebnis.*PnL \+1,25 USDT/);
        assert.match(await evaluate(`document.querySelector('#overview-short-radar').textContent`),
          /Beobachteter Drawdown.*0,65 USDT.*beobachtet \d\d:\d\d–\d\d:\d\d · 4 Bewertungen · größte Lücke 41 s/);
        assert.match(await evaluate(`document.querySelector('#overview-short-radar').textContent`),
          /Letzte offene Bewertung.*PnL \+0,40 USDT.*vor Funding · Stand .*Wien/);
        assert.match(await evaluate(`document.querySelector('#overview-short-radar').textContent`),
          /TP1-Vorwärtsvergleich.*Differenz \+0,13 USDT.*Paare: 1 Long \/ 2 Short.*Abweichender Ausstieg bei TP1: 2/);
        const daytraderGeometry=await evaluate(`(()=>{
          const card=document.querySelector('#overview-short-radar');
          const body=card.querySelector('.okx-body'), metrics=[...body.querySelectorAll('.okx-metric')];
          return {overflow:card.scrollWidth>card.clientWidth+1,bodyOverflow:body.scrollWidth>body.clientWidth+1,
            metrics:metrics.map(metric=>({label:metric.firstElementChild.textContent,
              overflow:metric.scrollWidth>metric.clientWidth+1,
              right:metric.getBoundingClientRect().right<=card.getBoundingClientRect().right+1}))};
        })()`);
        assert.equal(daytraderGeometry.overflow,false,`Daytrader card overflow at ${size.width}px`);
        assert.equal(daytraderGeometry.bodyOverflow,false,`Daytrader body overflow at ${size.width}px`);
        assert.ok(daytraderGeometry.metrics.every(metric=>!metric.overflow&&metric.right),
          `Daytrader metric layout at ${size.width}px: ${JSON.stringify(daytraderGeometry)}`);
        for (let attempt=0;attempt<150;attempt++) {
          if (await evaluate(`Boolean(document.querySelector('#paper-advisor .advisor-headline'))`)) break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('#view-strategies > details'), el=>[el.id,el.open])`),
          [['spot-discovery-section',false],['strategy-archive',false]]);
        for(let i=0;i<100;i++){
          if(await evaluate(`document.querySelector('#solana-meme-paper .pilot-status')?.textContent==='Pilot 5 · Läuft'`))break;
          await new Promise(resolve=>setTimeout(resolve,20));
        }
        assert.equal(await evaluate(`document.querySelector('#solana-meme-paper .pilot-status').closest('details').open===false`),true);
        for (let i=0;i<100;i++) {
          if (await evaluate("document.querySelector('#okx-demo-account [data-paper-lamp=on]') && !!document.querySelector('#solana-scanner-live [data-paper-lamp=on]')")) break;
          await new Promise(resolve=>setTimeout(resolve,20));
        }
        assert.equal(await evaluate("document.querySelector('#okx-demo-account > summary [data-paper-lamp]')?.textContent"),'Aktiv');
        assert.equal(await evaluate("document.querySelector('#solana-scanner-live > summary [data-paper-lamp]')?.textContent"),'Scan gerade eben');
        const agedScanner = await evaluate(`(()=>{
          const card = document.getElementById('solana-scanner-live');
          const clock = Date.now;
          try {
            Date.now = () => clock() + 90 * 60000;
            card.querySelector('select').dispatchEvent(new Event('change'));
            const lamp = card.querySelector('summary [data-paper-lamp]');
            return [card.open, lamp.dataset.paperLamp, lamp.textContent];
          } finally {
            Date.now = clock;
            card.querySelector('select').dispatchEvent(new Event('change'));
          }
        })()`);
        assert.deepEqual(agedScanner, [false, 'warn', 'Scan vor 90 Min. · veraltet']);
        if(size.mobile){
          // Read resting hit boxes once the view's entrance transform has finished.
          await evaluate(`Promise.all(document.querySelector('#view-strategies').getAnimations().map(a=>a.finished)).then(()=>true)`);
          const headers=await evaluate(`Array.from(document.querySelectorAll('#view-strategies > details > summary'),summary=>{
            const {width,height}=summary.getBoundingClientRect();
            return {id:summary.parentElement.id,width,height,cardWidth:summary.parentElement.clientWidth};
          })`);
          for(const header of headers){
            assert.ok(header.height>=56 && Math.abs(header.width-header.cardWidth)<=1,
              'mobile disclosure geometry at '+size.width+'px: '+JSON.stringify(header));
          }
        }
        assert.equal(await evaluate("document.querySelector('#okx-overview').contains(document.querySelector('#fib-bots'))"),true);
        assert.equal(await evaluate("document.querySelector('#okx-overview').closest('details')"),null);
        assert.equal(await evaluate("document.querySelector('#overview-okx-filter-demo').contains(document.querySelector('#okx-demo-account'))"),true);
        assert.equal(await evaluate("document.querySelector('#overview-okx-rejection-paper').contains(document.querySelector('#okx-short-study'))"),true);
        assert.match(await evaluate("document.querySelector('#overview-btc-macd-forward').textContent"),/0 \/ 672 Viertelstundenkerzen/);
        assert.match(await evaluate("document.querySelector('#overview-fib-confirmation-forward').textContent"),/0 von mindestens 50 Signalen/);
        assert.match(await evaluate("document.querySelector('#overview-btc-macd-trend-paper').textContent"),/0 von mindestens 30 abgeschlossenen Vergleichen/);
        const selection=await evaluate(`(()=>{
          const overview=document.getElementById('okx-overview');
          const archive=document.getElementById('okx-archived-models');
          const focus=[...overview.children].filter(card=>card.classList.contains('card')).map(card=>card.id);
          const wallet=document.getElementById('overview-wallet-paper');
          wallet.dataset.openPosition='true';
          document.getElementById('fib-bots').dispatchEvent(new Event('fib-positions'));
          const visible=document.getElementById('okx-open-risk').textContent.includes('Wallet-Trader');
          wallet.dataset.openPosition='false';
          document.getElementById('fib-bots').dispatchEvent(new Event('fib-positions'));
          return {focus,visible,archived:archive.contains(wallet),cleared:!document.getElementById('okx-open-risk').textContent.includes('Wallet-Trader')};
        })()`);
        assert.deepEqual(selection,{focus:['fib-bots'],
          visible:true,archived:true,cleared:true});
        await evaluate("document.querySelector('#strategy-archive').open=true;document.querySelector('#overview-btc-compound-paper-archive').open=true;document.querySelector('#overview-btc-compound-paper').open=true");
        const compound=await evaluate(`Array.from(document.querySelectorAll('.compound-bot'),bot=>{
          const summary=bot.querySelector('summary');
          return {label:summary.innerText,hidden:!bot.open,fits:summary.scrollWidth<=summary.clientWidth+1,
            accent:getComputedStyle(summary.querySelector('.compound-direction')).color};
        })`);
        assert.equal(compound.length,2);
        assert.notEqual(compound[0].accent,compound[1].accent);
        for(const bot of compound){
          assert.match(bot.label,/PnL 0,00 USDT/);
          assert.match(bot.label,/Risiko 5,00 USDT/);
          assert.ok(bot.hidden && bot.fits,'compact summary at '+size.width);
        }
        await evaluate("document.querySelector('#overview-btc-compound-paper-archive').open=false;document.querySelector('#overview-btc-compound-paper').open=false;document.querySelector('#strategy-archive').open=false");
        const overviewEvidence=evidence || process.env.V11_A2_EVIDENCE_DIR;
        if (overviewEvidence && size.width===390) {
          mkdirSync(overviewEvidence,{recursive:true});
          const image=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
          writeFileSync(join(overviewEvidence,'strategies-overview-390.png'),Buffer.from(image.data,'base64'));
        }
        await evaluate(`document.querySelector('#strategy-archive').open=true;document.querySelector('#paper-advisor').open=true;document.querySelector('#paper-reports-section').open=true`);
        const tile = await evaluate(`(()=>{
          const root=document.querySelector('#paper-advisor');
          return {overflow:root.scrollWidth>root.clientWidth+1, title:root.querySelector('.advisor-headline h3')?.textContent,
            loss:root.querySelector('.advisor-loss')?.textContent, detailsOpen:root.querySelector('.advisor-detail')?.open};
        })()`);
        assert.equal(tile.title,'Kaufen');
        assert.match(await evaluate(`document.querySelector('#paper-advisor .advisor-headline').textContent`),/1,19.*hinter Referenz/);
        assert.match(await evaluate(`document.querySelector('#paper-advisor [data-key="history"] > summary').textContent`),/Modell entschied bei 1 von 4/);
        const history = await evaluate(`document.querySelector('#paper-advisor [data-key="history"]').textContent`);
        assert.match(history, /Kostenfilter vor Modellaufruf/);
        assert.match(history, /Kostenfilter nach Kaufsignal/);
        assert.match(tile.loss,/-.*1,19/);
        assert.equal(tile.detailsOpen,false);
        const skipped = await evaluate(`document.querySelector('#paper-advisor .advisor-skipped > summary')?.textContent`);
        assert.match(skipped, /Ausgesetzt · Marktdaten fehlen/);
        assert.match(await evaluate(`document.querySelector('#paper-advisor [data-key="trades"]').textContent`),
          /Kein vollständiges Kauf-Verkauf-Paar/);
        assert.equal(tile.overflow,false,'pilot comparison fits the viewport at '+size.width);
        const pilotEvidence = evidence || process.env.V11_A2_EVIDENCE_DIR;
        if (pilotEvidence && size.width === 390) {
          mkdirSync(pilotEvidence,{recursive:true});
          await evaluate(`document.querySelector('#paper-advisor').scrollIntoView({block:'start'})`);
          const image=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
          writeFileSync(join(pilotEvidence,'paper-advisor-390.png'),Buffer.from(image.data,'base64'));
        }
        assert.match(await evaluate(`document.querySelector('#paired-paper-report-root').textContent`),
          /Checkpoint nicht verfügbar — NOT_FOUND/);
        for(let attempt=0;attempt<150;attempt++){
          if(await evaluate(`document.querySelector('#paper-cockpit-root.paper-cockpit') !== null`))break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.equal(await evaluate(`document.getElementById('paper-history-section').open`),false,
          'previous reports start collapsed');
        assert.equal(await evaluate(`(()=>{
          const summary=document.querySelector('#paper-history-section > summary');summary.focus();
          return document.activeElement===summary;
        })()`),true,'history disclosure is keyboard focusable');
        await key('Enter','Enter',13);
        assert.equal(await evaluate(`document.getElementById('paper-history-section').open`),true,
          'native Enter opens previous reports before reading or measuring them');
        assert.equal(intercepted.count(),0,'opening previous reports does not fetch a report');
        assert.equal(intercepted.pairedCount(),1,
          'opening history does not add paired reads');
        assert.equal(intercepted.progressCount(),1,
          'opening history does not add progress reads');
        const liveRead=await evaluate(`(()=>{
          const button=document.querySelector('#paper-cockpit-root button');
          return button?{text:button.textContent,height:button.getBoundingClientRect().height,
            disabled:button.disabled}:null;
        })()`);
        assert.ok(liveRead,'native browser module graph mounts the real controller');
        assert.equal(liveRead.height>=44,true,'manual report read target is at least 44px');
        assert.equal(intercepted.count(),0,'controller mount remains a no-read operation');
        assert.equal(intercepted.pairedCount(),1,
          'mounting the legacy report controller does not add paired reads');
        assert.equal(intercepted.progressCount(),1,
          'mounting report controllers does not add progress reads');
        assert.equal(await evaluate(`(()=>{
          const button=document.querySelector('#paper-cockpit-root button');
          button.focus();
          button.click();
          button.click();
          return document.activeElement===document.querySelector('#paper-cockpit-root button');
        })()`),true,'same-turn refresh activation preserves focus');
        for(let attempt=0;attempt<150;attempt++){
          if(await evaluate(`document.querySelector('#paper-cockpit-root').textContent.includes('Observation-only')`))break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(intercepted.count(),1,'same-turn activations produce exactly one generated-report GET');
        assert.ok(intercepted.host8hCount()>0,'the host8h dashboard receives only the intercepted unavailable fixture');
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-cockpit-root button')`),true,
          'refresh completion preserves keyboard focus');
        const delivered=await evaluate(`(()=>{
          const root=document.querySelector('#paper-cockpit-root');
          return {report:root.textContent.includes('Observation-only'),
            exactCash:root.textContent.includes('90071992547409931234 cents'),
            terminal:root.textContent.includes('Terminal report: INCOMPLETE'),
            noWorkerClaim:!root.textContent.includes('RUNNING')};
        })()`);
        assert.deepEqual(delivered,{report:true,exactCash:true,terminal:true,noWorkerClaim:true});
        if(size.width===sizes[0].width){
          await evaluate(`(()=>{
          const root=document.querySelector('#paper-cockpit-root');
          const details=document.querySelector('#paper-cockpit-root > details');
          window.paperCockpitFreshnessRefs={
            details,summary:details.querySelector(':scope > summary'),
            button:root.querySelector('button'),liveRegion:root.querySelector('[role="status"]')
          };
          details.open=true;
          window.paperCockpitFreshnessRefs.summary.focus();
        })()`);
          for(let attempt=0;attempt<400;attempt++){
            if(await evaluate(`document.querySelector('#paper-cockpit-root').dataset.state==='stale'`))break;
            await new Promise(resolve=>setTimeout(resolve,10));
          }
          assert.deepEqual(await evaluate(`(()=>{
            const root=document.querySelector('#paper-cockpit-root');
            const details=document.querySelector('#paper-cockpit-root > details');
            const summary=details.querySelector(':scope > summary');
            const refs=window.paperCockpitFreshnessRefs;
            return {state:root.dataset.state,open:details.open,
              sameDetails:details===refs.details,sameSummary:summary===refs.summary,
              sameButton:root.querySelector('button')===refs.button,
              sameLiveRegion:root.querySelector('[role="status"]')===refs.liveRegion,
              focusedSummary:document.activeElement===refs.summary,
              status:refs.liveRegion.textContent};
          })()`),{state:'stale',open:true,sameDetails:true,sameSummary:true,
            sameButton:true,sameLiveRegion:true,focusedSummary:true,
            status:'The report is stale under the shared display-only freshness policy.'},
          'the freshness deadline updates the mounted live region and preserves disclosure focus without a read');
          assert.equal(intercepted.count(),1,'freshness revalidation does not issue another request');
        }
        await evaluate(`document.querySelector('#nav').click()`);
        assert.equal(await evaluate(`document.querySelector('#paper-cockpit-root').textContent.includes('Observation-only')`),true,
          'clicking navigation whitespace does not deactivate the visible Strategies report');
        await evaluate(`document.querySelector('#nav button[data-v="command"]').click()`);
        assert.equal(await evaluate(`!document.querySelector('#paper-cockpit-root').textContent.includes('Observation-only')`),true,
          'navigation clears private report DOM');
        await evaluate(`document.querySelector('#nav button[data-v="strategies"]').click()`);
        assert.equal(intercepted.count(),1,'returning to the cockpit does not read automatically');
        for(let attempt=0;attempt<150&&intercepted.pairedCount()<2;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(intercepted.pairedCount(),2,
          'returning to active Strategies serves one additional mocked paired read');
        for(let attempt=0;attempt<150&&intercepted.progressSettled()<2;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.equal(intercepted.progressCount(),2,
          'returning to active Strategies performs one additional progress read');
        assert.equal(intercepted.progressSettled(),2,
          'the return-entry progress response settles before the next lifecycle step');
        await evaluate(`document.querySelector('#paper-cockpit-root button').focus()`);
        await key('Enter','Enter',13);
        for(let attempt=0;attempt<150;attempt++){
          if(await evaluate(`document.querySelector('#paper-cockpit-root').textContent.includes('Observation-only')`))break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.equal(intercepted.count(),2,'keyboard activation performs one explicit refresh');
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-cockpit-root button')`),true,
          'keyboard activation retains focus after the result renders');
        const restored=await evaluate(`(()=>{
          window.dispatchEvent(new Event('pagehide'));
          window.dispatchEvent(new Event('pageshow'));
          const root=document.querySelector('#paper-cockpit-root');
          return {state:root.dataset.state,button:!!root.querySelector('button'),
            privateData:root.textContent.includes('Observation-only')||
              root.textContent.includes('90071992547409931234')};
        })()`);
        assert.deepEqual(restored,{state:'auth-required',button:true,privateData:false},
          'pageshow restores the selected cockpit affordance but not private data');
        assert.equal(intercepted.count(),2,'navigation restoration never starts a read');
        await intercepted.unlockApp();
        assert.deepEqual(await evaluate(`(()=>{
          const root=document.querySelector('#paper-cockpit-root');
          return {appHidden:document.getElementById('app').hidden,state:root.dataset.state,
            button:!!root.querySelector('button'),
            privateData:root.textContent.includes('Observation-only')||
              root.textContent.includes('90071992547409931234')};
        })()`),{appHidden:false,state:'ready',button:true,privateData:false},
        'unlock after restoration keeps Strategies active without restoring the cleared report');
        assert.equal(intercepted.count(),2,'unlock after restoration does not start a report read');
        for(let attempt=0;attempt<150&&intercepted.pairedCount()<3;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(intercepted.pairedCount(),3,
          're-unlock while Strategies is active serves one mocked paired read');
        for(let attempt=0;attempt<150&&intercepted.progressSettled()<3;attempt++){
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.equal(intercepted.progressCount(),3,
          'the restored exact-route fixture intercepts one progress GET after re-unlock');
        assert.equal(intercepted.progressSettled(),3,
          'the re-unlock progress response settles before interception closes');
        assert.match(await evaluate(`document.querySelector('#paired-paper-report-root').textContent`),
          /Checkpoint nicht verfügbar — NOT_FOUND/);
        for(let attempt=0;attempt<150;attempt++){
          const settled=await evaluate(`(()=>{
            const root=document.querySelector('#paired-paper-report-root');
            const refresh=[...document.querySelectorAll(
              '#paired-paper-report-section button')].find(button =>
                button.textContent.trim()==='Gepaarte BTC/EUR-Quelle manuell prüfen');
            return root?.dataset.state==='empty' && !!refresh && !refresh.disabled;
          })()`);
          if(settled)break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        assert.equal(await evaluate(`(()=>{
          const root=document.querySelector('#paired-paper-report-root');
          const refresh=[...document.querySelectorAll(
            '#paired-paper-report-section button')].find(button =>
              button.textContent.trim()==='Gepaarte BTC/EUR-Quelle manuell prüfen');
          return root?.dataset.state==='empty' && !!refresh && !refresh.disabled;
        })()`),true,'mocked paired response settles and leaves refresh enabled');
        // Host8h automatically reads after re-unlock. Keep its generated 503
        // intercepted until settled; this state has no retry backoff and its
        // enabled refresh must remain the first native Tab target below.
        for(let attempt=0;attempt<150;attempt++){
          if(await evaluate(`document.querySelector('#spot-paper-host8h-root')?.dataset.state==='transport-not-provisioned' &&
            document.querySelector('#spot-paper-host8h-root button')?.disabled===false`))break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(await evaluate(`document.querySelector('#spot-paper-host8h-root')?.dataset.state==='transport-not-provisioned' &&
          document.querySelector('#spot-paper-host8h-root button')?.disabled===false`),true,
          'generated host8h transport result settles with an enabled keyboard refresh before interception ends');
        const resources=await evaluate(`performance.getEntriesByType('resource').map(row=>row.name)`);
        const approvedExternal=new Set([...strategyStatusEndpoints,...pionexReadEndpoints,pilotEndpoint,pilotStatusEndpoint,top100Endpoint,...followupEndpoints,swingCheckpointEndpoint,VERIFY_ENDPOINT,PAPER_REPORT_ENDPOINT,
          SPOT_PAPER_HOST8H_REPORT_ENDPOINT,SPOT_PAPER_PAIRED_REPORT_ENDPOINT,
          SPOT_PAPER_PAIRED_PROGRESS_ENDPOINT]);
        assert.ok(resources.every(url=>new URL(url).origin===new URL(hosted.url).origin ||
          approvedExternal.has(url)),
        'browser resources stay local or use only exact approved report/progress endpoints');
        assert.equal(intercepted.pairedCount(),3);
        assert.equal(intercepted.pairedSettled(),3);
        assert.equal(intercepted.progressCount(),3);
        assert.equal(intercepted.progressSettled(),3);
        await evaluate(`(async()=>{
          const model=await import('./paper-cockpit-model.js?v=B20-M11-FIX11');
          const view=await import('./paper-cockpit-view.js?v=B20-M11-FIX11');
          const report=model.getDemoPaperCockpitReport();
          const demoReport=model.getDemoPaperCockpitReport();
          report.experiment.id='run-'+('R'.repeat(220));
          report.controls.reservations=3;
          report.valuation.cashCents='92000';
          report.valuation.realizedNetPnlCents='250';
          report.trading.noTradeReasons=[{
            gate:'gate-'+('G'.repeat(96)),status:'UNKNOWN',reason:'reason-'+('R'.repeat(220))
          }];
          demoReport.experiment.id='demo-'+('D'.repeat(220));
          demoReport.trading.noTradeReasons=[{
            gate:'demo-gate-'+('G'.repeat(96)),status:'UNKNOWN',reason:'demo-reason-'+('R'.repeat(220))
          }];
          view.renderPaperCockpit(document.getElementById('paper-cockpit-root'),report,document,{
            demoReport,state:'ready',message:'Manual one-shot report read.',
            onRefresh:()=>{},loading:false
          });

          return true;
        })()`);
        const before=await evaluate(`(()=>{
          const root=document.querySelector('#paper-cockpit-root.paper-cockpit');
          const demo=root.querySelector(':scope > details');
          const summary=demo.querySelector(':scope > summary');
          const cells=[...root.querySelectorAll('.trust-cell')];
          const cash=cells.find(cell=>cell.querySelector('strong')?.textContent==='Cash');
          const pnl=cells.find(cell=>cell.querySelector('strong')?.textContent==='Realized net PnL');
          return {
            width:innerWidth,viewport:document.documentElement.clientWidth,
            documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,
            panelWidth:root.clientWidth,panelScrollWidth:root.scrollWidth,
            demoOpen:demo.open,summaryText:summary.innerText.trim(),
            accessibleName:summary.getAttribute('aria-label'),
            summaryHeight:summary.getBoundingClientRect().height,
            refreshHeight:root.querySelector('button').getBoundingClientRect().height,
            cashLabel:cash.querySelector('span').textContent,cashTone:cash.querySelector('span').className,
            pnlLabel:pnl.querySelector('span').textContent,pnlTone:pnl.querySelector('span').className,
            reservationText:[...root.querySelectorAll('p')].find(item=>item.textContent.includes('Reported reservation count'))?.textContent,
            longRunId:root.textContent.includes('run-'+('R'.repeat(220))),
            longReason:root.textContent.includes('reason-'+('R'.repeat(220)))
          };
        })()`);
        assert.equal(before.width,size.width);
        assert.ok(before.documentWidth<=before.viewport+1&&before.bodyWidth<=before.viewport+1,
          'document overflow at '+size.width+': '+JSON.stringify(before));
        assert.ok(before.panelScrollWidth<=before.panelWidth+1,
          'cockpit panel overflow at '+size.width+': '+JSON.stringify(before));
        assert.equal(before.demoOpen,false);
        assert.ok(before.refreshHeight>=44,'manual refresh target below 44px: '+JSON.stringify(before));
        assert.ok(before.summaryHeight>=44,'demo summary target below 44px: '+JSON.stringify(before));
        assert.ok(before.accessibleName.includes(before.summaryText),
          'accessible name must contain its visible label: '+JSON.stringify(before));
        assert.equal(before.cashLabel,'92000 cents');
        assert.equal(before.cashTone,'tone-muted','positive cash is a balance, not a profit gain');
        assert.equal(before.pnlLabel,'+250 cents');
        assert.equal(before.pnlTone,'tone-safe','known positive signed PnL retains its semantic color');
        assert.match(before.reservationText,/3/);
        assert.equal(before.longRunId,true);
        assert.equal(before.longReason,true);

        await evaluate(`document.querySelector('#paper-bot-overview-section').open=true`);
        await evaluate("document.getElementById('strategy-archive').open=false");
        const focus=await evaluate(`(()=>{
          document.getElementById('app-main').focus();
          return document.activeElement===document.getElementById('app-main');
        })()`);
        assert.equal(focus,true);
        await key('Tab','Tab',9);
        // The "Heute · Demo-Strategien" card comes first: each of its rows is a keyboard-reachable button.
        for(let attempt=0;attempt<12&&await evaluate(`Boolean(document.activeElement?.closest('.meridian-today'))`);attempt++){
          await key('Tab','Tab',9);
        }
        const overviewControls=await evaluate(`(()=>{const controls=root=>[...root.querySelectorAll('summary,.okx-research a')].flatMap(summary=>{
          if(summary.matches('.okx-research a'))return ['#'+summary.id];
          const owner=summary.parentElement;
          if(owner.id.startsWith('overview-')||owner.id==='okx-demo-account'||owner.id==='okx-short-study'||owner.id==='grid-arm-comparison')return ['#'+owner.id+' > summary'];
          if(owner.dataset.comparison)return ['[data-comparison="'+owner.dataset.comparison+'"] > summary'];
          if(owner.matches('.carry-books'))return ['.carry-books > summary'];
          if(owner.matches('.carry-cash'))return ['.carry-cash > summary'];
          if(owner.matches('.carry-accounting'))return ['.carry-accounting[data-account="'+owner.dataset.account+'"] > summary'];
          if(owner.matches('.fib-waiting'))return ['.fib-waiting > summary'];
          if(owner.dataset.frame)return ['[data-frame="'+owner.dataset.frame+'"] > summary'];
          if(owner.matches('.swing-arm'))return ['.swing-arm[data-arm="'+owner.dataset.arm+'"] > summary'];
          if(owner.matches('.compound-bot'))return ['.compound-bot[data-side="'+owner.dataset.side+'"] > summary'];
          return [];
        });return {active:controls(document.getElementById('okx-overview')),parked:controls(document.getElementById('okx-archived-models'))};})()`);
        assert.equal(overviewControls.active.filter(selector=>selector.includes('data-frame')).length,1);
        for (const selector of [...overviewControls.active,'#spot-discovery-section > summary','#strategy-archive > summary','#solana-scanner-live > summary',...overviewControls.parked,'#top100-paper > summary','#solana-meme-paper > summary','#paper-advisor > summary', '.advisor-detail > summary', '[data-key="v4-duel"] > summary', '[data-key="history"] > summary', '[data-key="trades"] > summary', '[data-advisor-live]', '[data-advisor-file]', '#paper-reports-section > summary']) {
          assert.equal(await evaluate(`document.activeElement===document.querySelector('${selector}')`),
            true, 'live pilot control is reachable in document order: '+selector);
          if(selector==='#strategy-archive > summary'||selector==='.fib-waiting > summary'||selector==='.carry-cash > summary'||selector.startsWith('#overview-')){
            if(!await evaluate(`document.querySelector('${selector}').parentElement.open`))await key('Enter','Enter',13);
          }
          await key('Tab','Tab',9);
        }
        assert.equal(await evaluate("document.querySelector('#paper-history-section').contains(document.querySelector('#spot-paper-host8h-root'))"),true);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-bot-overview-section > summary')`),
          true,'Paper-bot overview disclosure follows the live pilot controls');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-bot-overview-section button')`),
          true,'overview refresh is keyboard reachable before its disclosure controls');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-bot-overview-root button')`),
          true,'open-all disclosure is keyboard reachable');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelectorAll('#paper-bot-overview-root button')[1]`),
          true,'close-all disclosure is keyboard reachable');
        for(let attempt=0;attempt<30&&
            !(await evaluate(`document.activeElement===document.querySelector('#paired-paper-report-section > summary')`));attempt++){
          await key('Tab','Tab',9);
        }
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paired-paper-report-section > summary')`),
          true,'paired Paper disclosure follows the overview controls and cards');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#paper-history-section > summary')`),
          true,'the history disclosure follows the new Paper-bot sections');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#spot-paper-cockpit-root button')`),
          true,'Strategies card exposes its manual BTC/EUR refresh before the legacy Paper card');
        await key('Tab','Tab',9);
        assert.equal(await evaluate(`document.activeElement===document.querySelector('#spot-paper-cockpit-root > details > summary')`),
          true,'offline fixture disclosure follows the BTC/EUR refresh affordance');
        await key('Tab','Tab',9);
        const refreshTab=await evaluate(`document.activeElement===document.querySelector('#paper-cockpit-root button')`);
        if(size.width===390){
          const at=new Date().toISOString();
          const account={equityUsd:1000,netUsd:0,closed:0,activeDays:0,maxDrawdownPct:0};
          const formatted=await evaluate(`Object.fromEntries([1000,0,-2].map(value=>[value,new Intl.NumberFormat('de-AT',{style:'currency',currency:'USD'}).format(value)]))`);
          for(const [equityUsd,netUsd] of [[null,null],[1000,null],[null,0],[1000,-2]]){
            intercepted.setUsdRound({schema:'MERIDIAN_USD_ROUND_V1',pair:'BTC/USD',at,start:at,
              arms:{v3:account,v4:account,cash:account,btcHold:{...account,equityUsd,netUsd}}});
            await evaluate("document.querySelector('#paper-advisor [data-advisor-live]').click()");
            let cells;
            for(let attempt=0;attempt<100&&!cells;attempt++){
              cells=await evaluate(`(()=>{
                const row=[...document.querySelectorAll('#paper-advisor tbody tr')]
                  .find(row=>row.cells[0].textContent==='BTC halten');
                return row ? [row.cells[1].textContent,row.cells[2].textContent,row.cells[2].className] : null;
              })()`);
              if(!cells)await new Promise(resolve=>setTimeout(resolve,10));
            }
            assert.deepEqual(cells,[equityUsd===null?'Bewertung fehlt':formatted[equityUsd],
              netUsd===null?'Bewertung fehlt':formatted[netUsd],netUsd<0?'advisor-loss':'']);
          }
        }
        intercepted.assertHealthy();
        await intercepted.close();
        assert.equal(refreshTab,true,'native Tab focuses the manual report read affordance');
        await key('Tab','Tab',9);
        const tabState=await evaluate(`(()=>{
          const summary=document.querySelector('#paper-cockpit-root > details > summary');
          const style=getComputedStyle(summary);
          return {focused:document.activeElement===summary,outline:style.outlineStyle,
            outlineWidth:style.outlineWidth};
        })()`);
        assert.equal(tabState.focused,true,'native Tab must focus the demo disclosure summary at '+size.width);
        assert.equal(tabState.outline,'solid','keyboard focus must remain visible');
        assert.ok(parseFloat(tabState.outlineWidth)>=2);
        await key('Enter','Enter',13);
        assert.deepEqual(await evaluate(`(()=>{
          const details=document.querySelector('#paper-cockpit-root > details');
          return {open:details.open,focused:document.activeElement===details.querySelector('summary')};
        })()`),{open:true,focused:true},'Enter opens the demo and preserves summary focus');
        await key(' ','Space',32);
        assert.deepEqual(await evaluate(`(()=>{
          const details=document.querySelector('#paper-cockpit-root > details');
          return {open:details.open,focused:document.activeElement===details.querySelector('summary')};
        })()`),{open:false,focused:true},'Space closes the demo and preserves summary focus');
        await key(' ','Space',32);
        const reopened=await evaluate(`(()=>{
          const details=document.querySelector('#paper-cockpit-root > details');
          const root=document.querySelector('#paper-cockpit-root');
          return {
            open:details.open,focused:document.activeElement===details.querySelector('summary'),
            width:innerWidth,viewport:document.documentElement.clientWidth,
            documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,
            panelWidth:root.clientWidth,panelScrollWidth:root.scrollWidth,
            detailsWidth:details.clientWidth,detailsScrollWidth:details.scrollWidth,
            longRunId:details.textContent.includes('demo-'+('D'.repeat(220))),
            longReason:details.textContent.includes('demo-reason-'+('R'.repeat(220))),
            overflowingDescendants:[...details.querySelectorAll('*')]
              .filter(element=>element.scrollWidth>element.clientWidth+1)
              .map(element=>({tag:element.tagName,className:element.className,
                clientWidth:element.clientWidth,scrollWidth:element.scrollWidth}))
          };
        })()`);
        assert.equal(reopened.open,true,'native Space must reopen the demo');
        assert.equal(reopened.focused,true,'native Space must preserve summary focus');
        assert.equal(reopened.width,size.width);
        assert.ok(reopened.documentWidth<=reopened.viewport+1&&reopened.bodyWidth<=reopened.viewport+1,
          'expanded demo document/body overflow at '+size.width+': '+JSON.stringify(reopened));
        assert.ok(reopened.panelScrollWidth<=reopened.panelWidth+1,
          'expanded cockpit panel overflow at '+size.width+': '+JSON.stringify(reopened));
        assert.ok(reopened.detailsScrollWidth<=reopened.detailsWidth+1,
          'expanded demo details overflow at '+size.width+': '+JSON.stringify(reopened));
        assert.equal(reopened.longRunId,true,'long run ID must render inside the expanded demo');
        assert.equal(reopened.longReason,true,'long rejection reason must render inside the expanded demo');
        assert.deepEqual(reopened.overflowingDescendants,[],
          'expanded demo descendants must fit at '+size.width+': '+JSON.stringify(reopened));
        if(evidence){
          mkdirSync(evidence,{recursive:true});
          await evaluate(`(()=>{
            const summary=document.querySelector('#paper-cockpit-root > details > summary');
            summary.blur();summary.scrollIntoView({block:'start'});
          })()`);
          const image=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
          writeFileSync(join(evidence,`paper-cockpit-${size.width}.png`),Buffer.from(image.data,'base64'));
        }
        return {
          width:size.width,viewport:before.viewport,documentWidth:before.documentWidth,
          panelWidth:before.panelWidth,panelScrollWidth:before.panelScrollWidth,
          summaryHeight:before.summaryHeight,nativeTab:tabState.focused,
          refreshHeight:before.refreshHeight,
          enterOpen:true,spaceClose:true,spaceReopen:true,cash:before.cashLabel,
          cashTone:before.cashTone,pnl:before.pnlLabel,pnlTone:before.pnlTone,
          expandedDocumentWidth:reopened.documentWidth,expandedBodyWidth:reopened.bodyWidth,
          expandedPanelWidth:reopened.panelWidth,expandedDetailsWidth:reopened.detailsWidth,
          expandedDetailsScrollWidth:reopened.detailsScrollWidth,
          expandedLongRunId:reopened.longRunId,expandedLongReason:reopened.longReason
        };
      },size.height);
      console.log('V11_PAPER_COCKPIT_SIZE',JSON.stringify(metrics));
    }
  }finally{
    await hosted.close();
  }
});

test('early Strategies navigation remains active when its module bootstrap initializes',{timeout:60000},async()=>{
  if(typeof WebSocket!=='function'){
    const name='early Strategies navigation remains active when its module bootstrap initializes';
    const child=runFlaggedBrowserTest(name,55000);
    assert.equal(child.status,0,String(child.stdout).slice(-2500)+String(child.stderr).slice(-1000));
    forwardCdpStartupRecoveryDiagnostic(child.stdout);
    assertNamedTestPassed(child.stdout,name);
    return;
  }
  assert.ok(chrome,'Chrome required; early navigation race cannot be skipped');
  const hosted=await startV11StaticServer();
  try{
    let intercepted;
    await withMobileChrome(chrome,375,hosted.url,async call=>{
      try{
        const earlyClick=await call('Runtime.evaluate',{expression:'window.__paperCockpitEarlyNavigation===true',
          returnByValue:true});
        assert.equal(earlyClick.result?.value,true,'Strategies was selected before the module bootstrap loaded');
        const beforeUnlock=await call('Runtime.evaluate',{expression:`(()=>{
          const root=document.querySelector('#paper-cockpit-root');
          return {selected:document.querySelector('#nav button[aria-current="page"]')?.dataset.v,
            state:root?.dataset.state,button:!!root?.querySelector('button')};
        })()`,returnByValue:true});
        assert.deepEqual(beforeUnlock.result?.value,{selected:'strategies',state:'auth-required',button:true});
        await intercepted.unlockApp();
        const afterUnlock=await call('Runtime.evaluate',{expression:`(()=>{
          const root=document.querySelector('#paper-cockpit-root');
          return {selected:document.querySelector('#nav button[aria-current="page"]')?.dataset.v,
            state:root?.dataset.state,button:!!root?.querySelector('button')};
        })()`,returnByValue:true});
        assert.deepEqual(afterUnlock.result?.value,{selected:'strategies',state:'ready',button:true});
        assert.equal(intercepted.count(),0,'early selection and unlock never start a report read');
        let hostSettled=false;
        for(let attempt=0;attempt<150;attempt++){
          const state=await call('Runtime.evaluate',{expression:`document.querySelector('#spot-paper-host8h-root')?.dataset.state==='transport-not-provisioned' && document.querySelector('#spot-paper-host8h-root button')?.disabled===false`,returnByValue:true});
          hostSettled=state.result?.value===true;
          if(hostSettled)break;
          await new Promise(resolve=>setTimeout(resolve,10));
        }
        intercepted.assertHealthy();
        assert.equal(hostSettled,true,'early-navigation host report settles before interception ends');
        assert.ok(intercepted.host8hCount()>0,'early-navigation host report uses the generated fixture');
      }finally{await intercepted.close();}
    },844,async call=>{
      const report=projectOperatorReport(reportFixtures.readOnlyCheckpoint());
      let selected=false;
      intercepted=await interceptGeneratedPaperReport(call,report,new URL(hosted.url).origin,async request=>{
        if(selected||!new URL(request.url).pathname.endsWith('/strategy-workspace-bootstrap.js'))return;
        for(let attempt=0;attempt<50&&!selected;attempt++){
          const clicked=await call('Runtime.evaluate',{expression:`(()=>{
            const button=document.querySelector('#nav button[data-v="strategies"]');
            if(!button)return false;
            button.click();
            const active=button.getAttribute('aria-current')==='page';
            if(active)window.__paperCockpitEarlyNavigation=true;
            return active;
          })()`,returnByValue:true});
          selected=clicked.result?.value===true;
          if(!selected)await new Promise(resolve=>setTimeout(resolve,10));
        }
      });
    });
  }finally{await hosted.close();}
});

test('Command shows total equity, daily summary and paper scalpers while Strategies can retry a failed bootstrap',async()=>{
  const name='Command shows total equity, daily summary and paper scalpers while Strategies can retry a failed bootstrap';
  if(typeof WebSocket!=='function'){
    const child=runFlaggedBrowserTest(name,60000);
    assert.equal(child.status,0,child.stdout+child.stderr);
    assertNamedTestPassed(child.stdout,name);
    return;
  }
  const hosted=await startV11StaticServer();
  try {
    await withMobileChrome(chrome,375,hosted.url,async call=>{
      const evaluate=async expression=>{
        const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
        assert.ok(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));
        return result.result.value;
      };
      await evaluate(`(()=>{
        const original=window.fetch;
        window.fetch=(url,options)=>{
          if(String(url)===${JSON.stringify(swingCheckpointEndpoint)})return Promise.resolve(new Response(JSON.stringify({
            start:100,lastTick:200,cash:{fixed:1e9,runner:1e9},positions:{},
            candidates:{one:{diagnostics:{latest:{outcome:'rise'}}}}})));
          if(String(url).startsWith('https://') && String(url)!==${JSON.stringify(VERIFY_ENDPOINT)})
            return Promise.resolve(new Response('{}',{status:503}));
          return original(url,options);
        };
        return true;
      })()`);
      await unlockAppThroughGate(call);
      await call('Fetch.enable',{patterns:[{urlPattern:'*strategy-workspace-bootstrap.js*'}]});
      const wait=async predicate=>{
        for(let i=0;i<100;i++){
          if(await evaluate(predicate))return;
          await new Promise(resolve=>setTimeout(resolve,25));
        }
        assert.fail(predicate);
      };
      await wait("!!document.querySelector('#view-command .account-total')");
      assert.deepEqual(await evaluate("Array.from(document.querySelector('#view-command').children).filter(x=>x.getClientRects().length).map(x=>x.className)"),['card account-total','card meridian-today','scalper-accounts']);
      assert.equal(await evaluate("document.querySelector('.account-total .portfolio-value').textContent"),'—');
      assert.match(await evaluate("document.querySelector('.account-total p').textContent"),/Pionex.*Ledger.*OKX/);
      await evaluate("document.querySelector('[data-v=strategies]').click();true");
      await wait("document.querySelector('#strategy-load-status button')?.textContent==='Erneut laden'");
      await evaluate("document.querySelector('#strategy-load-status button').click();true");
      await wait("!!document.getElementById('paper-research-section')");
      assert.equal(await evaluate("document.querySelectorAll('#solana-meme-paper').length"),1);
    },667,async call=>{
      call.onEvent('Fetch.requestPaused',event=>{
        if(event.request.url.includes('strategy-workspace-bootstrap.js') && !event.request.url.includes('&retry='))
          void call('Fetch.failRequest',{requestId:event.requestId,errorReason:'Failed'});
        else if(event.request.url.includes('strategy-workspace-bootstrap.js'))
          void call('Fetch.continueRequest',{requestId:event.requestId});
      });
      await call('Fetch.enable',{patterns:[{urlPattern:'*strategy-workspace-bootstrap.js*'}]});
    });
  }finally{await hosted.close();}
});

import {readScalpers} from "./scalper-status.js";
import {liquidationPushRoute} from './pionex-liquidation-push.js';
import {nativePushRoute} from './native-push.js';
import {createFibClock, companionSchedules} from './okx-fib-clock.mjs';
import {confirmMultiTerms} from './pionex-multi-confirmation.js';
import {commandHistory} from './command-history.js';
import {pionexReadGet} from './pionex-read-client.js';
import {latestPilotReport} from "./paper-advisor-gateway.js";
import http from "node:http";
import fs from "node:fs/promises";
import crypto from "node:crypto";
import pg from "pg";
import { researchComparison } from "./research-analytics.js";
import { mergePrivateDashboard, privateDashboardPublicReceipt } from "./private-dashboard-update.js";
import { mergeVenueHoldings } from "./private-holdings-sync.js";
import { saveLedgerManualSnapshot } from "./ledger-manual-snapshot.js";
import {readPionexHistory} from "./pionex-history-store.js";
import {readWealth} from './wealth-marks.js';
import { readPortfolioHistory } from "./portfolio-history-store.js";
import { marketKlinesSnapshot } from "./market-feed-gateway.js";
import { buildAssetWatchApiSnapshot } from "./asset-watch-bridge.js";
import { createAssetWatchShareToken,verifyAssetWatchShareToken,rotateAssetWatchShareState,revokeAssetWatchShareState,assetWatchShareEnabled } from "./asset-watch-share.js";
import { verifyGithubActionsOidc } from "./github-actions-oidc.js";
import { encryptAssetWatchMirror } from "./asset-watch-mirror-crypto.js";
import { reconcilePortfolioAuthority,portfolioAuthorityReceipt } from "./portfolio-authority-update.js";
import { confirmReviewedLedger } from "./ledger-reviewed-authority.js";
import { capturePortfolioHistoryOnce } from "./portfolio-history-runtime.js";
import { buildPaperExecutionAuditExport } from "./paper-execution-audit-v2-export.js";
import {
  attachPrivateReportPoolErrorHandler,
  createPrivatePaperReportPoolOptions,
  createPrivateReportStore,
} from "./private-report-store.mjs";
import {
  handleReportGatewayRequest,
  reportTransferGatewayConfig,
  writeReportRouteEarlyResponse,
  writeReportRouteResponse
} from "./report-transfer-gateway.mjs";
import {
  handleSpotPaperReportGatewayRequest,
  spotPaperReportGatewayConfig,
  writeSpotPaperReportRouteResponse
} from "./spot-paper-report-gateway.mjs";
import {
  handleSpotPaperHost8hReportGatewayRequest,
  spotPaperHost8hReportGatewayConfig,
  writeSpotPaperHost8hReportRouteResponse
} from "./spot-paper-host8h-report-gateway.mjs";
import {
  handleSpotPaperPairedReportGatewayRequest,
  spotPaperPairedReportGatewayConfig,
  writeSpotPaperPairedReportRouteResponse
} from "./spot-paper-paired-report-gateway.mjs";
import {createPrivatePairedProgressStore} from "./private-paired-progress-store.mjs";
import {
  handleSpotPaperPairedProgressGatewayRequest,
  spotPaperPairedProgressGatewayConfig,
  writeSpotPaperPairedProgressRouteResponse
} from "./spot-paper-paired-progress-gateway.mjs";

const { Pool } = pg;
const RELEASE=JSON.parse(await fs.readFile(new URL("./version.json",import.meta.url),"utf8"));
const DEPLOYMENT_SHA=String(process.env.NF_DEPLOYMENT_SHA||process.env.GITHUB_SHA||"").trim();
const EXTERNAL_PORT = Number(process.env.PORT || 10000);
const INTERNAL_PORT = Number(process.env.MERIDIAN_INTERNAL_PORT || (EXTERNAL_PORT + 1));
const READ_TOKEN_HASH=String(process.env.MERIDIAN_READ_TOKEN_SHA256||"").trim().toLowerCase();
const READ_AUTH_SOURCE=/^[a-f0-9]{64}$/.test(READ_TOKEN_HASH)?"ENV":READ_TOKEN_HASH?"INVALID_ENV":"MISSING_ENV";
const WRITE_TOKEN_HASH = String(process.env.MERIDIAN_WRITE_TOKEN_SHA256 || "").trim().toLowerCase();
const ALLOWED_ORIGINS = new Set(
  String(process.env.MERIDIAN_ALLOWED_ORIGINS || "https://achi1984.github.io,http://localhost:3000,http://127.0.0.1:3000")
    .split(",").map(x=>x.trim()).filter(Boolean)
);
const PRIVATE_STATE_KEY = "private_dashboard_v1";
const ASSET_WATCH_SHARE_STATE_KEY = "asset_watch_share_v1";
const DATABASE_URL = process.env.DATABASE_URL || "";
const PAPER_REPORT_CONFIG = reportTransferGatewayConfig();
const SPOT_PAPER_REPORT_CONFIG = spotPaperReportGatewayConfig();
const SPOT_PAPER_HOST8H_REPORT_CONFIG = spotPaperHost8hReportGatewayConfig();
const SPOT_PAPER_PAIRED_REPORT_CONFIG = spotPaperPairedReportGatewayConfig();
const SPOT_PAPER_PAIRED_PROGRESS_CONFIG = spotPaperPairedProgressGatewayConfig();
const PIONEX_BOT_READ_CONFIGURED=!!(
  String(process.env.PIONEX_BOT_READ_API_KEY||process.env.PIONEX_API_KEY||'').trim() &&
  String(process.env.PIONEX_BOT_READ_API_SECRET||process.env.PIONEX_API_SECRET||'').trim()
);
const PIONEX_READ_CONFIGURED=!!(
  String(process.env.PIONEX_READ_API_KEY||process.env.PIONEX_API_KEY||'').trim() &&
  String(process.env.PIONEX_READ_API_SECRET||process.env.PIONEX_API_SECRET||'').trim()
);
const OKX_PORTFOLIO_AUTHORITY_CONFIGURED=!!(
  String(process.env.OKX_READ_API_KEY||'').trim() &&
  String(process.env.OKX_READ_API_SECRET||'').trim() &&
  String(process.env.OKX_READ_API_PASSPHRASE||'').trim()
);
const PUBLIC_PATHS = new Set(["/","/health","/api/bot-observer"]);
const PROTECTED_PREFIXES = [
  "/api/status","/api/paper","/api/events","/api/signals","/api/evidence",
  "/api/shadow-v1","/api/challenger-v2","/api/challenger-v3","/api/funding-carry-v1","/api/regime-v1","/api/backtests","/api/activity-summary","/api/research-analytics",
  "/api/public-status","/api/assistant",
  "/api/private/"
];

function sha256(v){return crypto.createHash("sha256").update(String(v)).digest("hex");}
function bearer(req){
  const h=String(req.headers.authorization||"");
  return h.startsWith("Bearer ")?h.slice(7).trim():"";
}
function hashAuthorized(token,expectedHash){
  if(!token||!/^[a-f0-9]{64}$/.test(expectedHash))return false;
  return crypto.timingSafeEqual(Buffer.from(sha256(token),"hex"),Buffer.from(expectedHash,"hex"));
}
function authorizedRead(req){return hashAuthorized(bearer(req),READ_TOKEN_HASH);}
function writeToken(req){return String(req.headers["x-meridian-write-token"]||"").trim();}
function authorizedWrite(req){return hashAuthorized(writeToken(req),WRITE_TOKEN_HASH);}
function authorizedWriteToken(token){return hashAuthorized(String(token||"").trim(),WRITE_TOKEN_HASH);}
async function authorizedAssetWatchShare(u){
  const token=String(u?.searchParams?.get("share")||"").trim();
  if(!token)return false;
  const state=await stateGet(ASSET_WATCH_SHARE_STATE_KEY);
  return assetWatchShareEnabled(state)&&verifyAssetWatchShareToken(token,state.tokenHash);
}
function isProtected(pathname){
  return PROTECTED_PREFIXES.some(p=>pathname===p || pathname.startsWith(p.endsWith("/")?p:p+"/"));
}
function allowOrigin(req){
  const origin=String(req.headers.origin||"");
  if(!origin)return "";
  return ALLOWED_ORIGINS.has(origin)?origin:null;
}
function writeJson(res,code,body,origin=""){
  const raw=JSON.stringify(body);
  const h={
    "content-type":"application/json; charset=utf-8",
    "content-length":Buffer.byteLength(raw),
    "cache-control":"no-store",
    "vary":"Origin",
    "x-content-type-options":"nosniff"
  };
  if(origin)h["access-control-allow-origin"]=origin;
  res.writeHead(code,h);res.end(raw);
}
function corsPreflight(req,res,origin){
  if(origin===null)return writeJson(res,403,{error:"origin_not_allowed"});
  res.writeHead(204,{
    ...(origin?{"access-control-allow-origin":origin}:{}),
    "access-control-allow-headers":"content-type, authorization, x-meridian-write-token",
    "access-control-allow-methods":"GET,POST,OPTIONS",
    "access-control-max-age":"600",
    "vary":"Origin"
  });res.end();
}
async function readJsonBody(req,maxBytes=131072){
  const chunks=[];let size=0;
  for await(const chunk of req){
    size+=chunk.length;
    if(size>maxBytes){const e=new Error("request_body_too_large");e.code="BODY_TOO_LARGE";throw e;}
    chunks.push(chunk);
  }
  if(!chunks.length)return {};
  try{return JSON.parse(Buffer.concat(chunks).toString("utf8"));}
  catch(_e){const e=new Error("invalid_json");e.code="INVALID_JSON";throw e;}
}

let privatePool=null;
let privatePaperReportPool=null;
let privatePaperReportStore=null;
let privateSpotPaperReportStore=null;
let privateSpotPaperHost8hReportStore=null;
let privateSpotPaperPairedReportStore=null;
let privateSpotPaperPairedProgressStore=null;
function pool(){
  if(!DATABASE_URL)return null;
  if(!privatePool)privatePool=new Pool({connectionString:DATABASE_URL,ssl:{rejectUnauthorized:false}});
  return privatePool;
}
function paperReportPool(){
  if(!DATABASE_URL)return null;
  if(!privatePaperReportPool){
    privatePaperReportPool=attachPrivateReportPoolErrorHandler(new Pool(
      createPrivatePaperReportPoolOptions(DATABASE_URL)
    ));
  }
  return privatePaperReportPool;
}
function paperReportStore(){
  if(!DATABASE_URL)return null;
  if(!privatePaperReportStore){
    privatePaperReportStore=createPrivateReportStore(paperReportPool());
  }
  return privatePaperReportStore;
}
function spotPaperReportStore(){
  if(!DATABASE_URL)return null;
  if(!privateSpotPaperReportStore){
    privateSpotPaperReportStore=createPrivateReportStore(paperReportPool(),{
      tableName:"meridian_spot_paper_reports"
    });
  }
  return privateSpotPaperReportStore;
}
function spotPaperHost8hReportStore(){
  if(!DATABASE_URL)return null;
  if(!privateSpotPaperHost8hReportStore){
    privateSpotPaperHost8hReportStore=createPrivateReportStore(paperReportPool(),{
      tableName:"meridian_spot_paper_host8h_reports"
    });
  }
  return privateSpotPaperHost8hReportStore;
}
function spotPaperPairedReportStore(){
  if(!DATABASE_URL)return null;
  if(!privateSpotPaperPairedReportStore){
    privateSpotPaperPairedReportStore=createPrivateReportStore(paperReportPool(),{
      tableName:"meridian_spot_paper_paired_reports"
    });
  }
  return privateSpotPaperPairedReportStore;
}
function spotPaperPairedProgressStore(){
  if(!DATABASE_URL)return null;
  if(!privateSpotPaperPairedProgressStore){
    privateSpotPaperPairedProgressStore=createPrivatePairedProgressStore(paperReportPool());
  }
  return privateSpotPaperPairedProgressStore;
}
async function stateGet(key){
  const p=pool(); if(!p)return null;
  const r=await p.query("SELECT value FROM meridian_state WHERE key=$1",[key]);
  return r.rows[0]?.value??null;
}
async function stateSet(key,value){
  const p=pool(); if(!p)return false;
  await p.query(`INSERT INTO meridian_state(key,value,updated_at)
    VALUES($1,$2::jsonb,now())
    ON CONFLICT(key) DO UPDATE SET value=EXCLUDED.value,updated_at=now()`,[key,JSON.stringify(value)]);
  return true;
}
function looksPrivateDashboard(x){
  return !!x && typeof x==="object" &&
    (Array.isArray(x?.portfolio?.holdings) && x.portfolio.holdings.length>0 ||
     Array.isArray(x?.pionexRisk?.bots) && x.pionexRisk.bots.length>0);
}
async function migrateStaticDashboardOnce(){
  if(!pool())return {ok:false,reason:"no_database"};
  const existing=await stateGet(PRIVATE_STATE_KEY);
  if(existing)return {ok:true,migrated:false,reason:"already_present"};
  try{
    const raw=await fs.readFile(new URL("./data.json",import.meta.url),"utf8");
    const data=JSON.parse(raw);
    if(!looksPrivateDashboard(data))return {ok:false,reason:"static_data_not_private_or_already_scrubbed"};
    await stateSet(PRIVATE_STATE_KEY,{...data,privateStorageVersion:"1",migratedAt:new Date().toISOString()});
    return {ok:true,migrated:true};
  }catch(e){return {ok:false,reason:String(e?.message||e)};}
}
async function activitySummary(){
  const p=pool();
  const defs={
    baseline:["POSITION_OPENED","POSITION_CLOSED"],
    shadow:["SHADOW_V1_POSITION_OPENED","SHADOW_V1_POSITION_CLOSED"],
    challenger:["CHALLENGER_V2_POSITION_OPENED","CHALLENGER_V2_POSITION_CLOSED"],
    regime:["REGIME_V1_POSITION_OPENED","REGIME_V1_POSITION_CLOSED"]
  };
  if(!p){
    return {coverageComplete:false,source:"NO_DATABASE",generatedAt:new Date().toISOString(),ledgers:{}};
  }
  const out={};
  for(const [key,[openType,closeType]] of Object.entries(defs)){
    const r=await p.query(`
      SELECT
        min(created_at) FILTER (WHERE type=$1 OR type=$2) AS first_event,
        max(created_at) FILTER (WHERE type=$1 OR type=$2) AS last_event,
        count(*) FILTER (WHERE type=$1)::int AS opened,
        count(*) FILTER (WHERE type=$2)::int AS closed,
        count(*) FILTER (WHERE type=$2 AND created_at>=now()-interval '7 days')::int AS closed_7d,
        count(DISTINCT (created_at AT TIME ZONE 'UTC')::date) FILTER (WHERE type=$1 OR type=$2)::int AS active_days
      FROM meridian_events WHERE type=$1 OR type=$2`,[openType,closeType]);
    const q=r.rows[0]||{};
    out[key]={
      firstEvent:q.first_event||null,lastEvent:q.last_event||null,
      opened:Number(q.opened||0),closed:Number(q.closed||0),closed7d:Number(q.closed_7d||0),
      activeDays:Number(q.active_days||0)
    };
  }
  const starts=Object.values(out).map(x=>x.firstEvent?Date.parse(x.firstEvent):NaN).filter(Number.isFinite);
  const ends=Object.values(out).map(x=>x.lastEvent?Date.parse(x.lastEvent):NaN).filter(Number.isFinite);
  const commonStart=starts.length===Object.keys(defs).length?Math.max(...starts):null;
  const commonEnd=ends.length===Object.keys(defs).length?Math.min(...ends):null;
  const common={};
  if(Number.isFinite(commonStart)&&Number.isFinite(commonEnd)&&commonEnd>commonStart){
    for(const [key,[openType,closeType]] of Object.entries(defs)){
      const r=await p.query(`
        SELECT
          count(*) FILTER (WHERE type=$1)::int AS opened,
          count(*) FILTER (WHERE type=$2)::int AS closed,
          count(*) FILTER (WHERE type=$2 AND created_at>=GREATEST(to_timestamp($3/1000.0),to_timestamp($4/1000.0)-interval '7 days'))::int AS closed_7d,
          count(DISTINCT (created_at AT TIME ZONE 'UTC')::date) FILTER (WHERE type=$1 OR type=$2)::int AS active_days
        FROM meridian_events
        WHERE (type=$1 OR type=$2) AND created_at>=to_timestamp($3/1000.0) AND created_at<=to_timestamp($4/1000.0)`,
        [openType,closeType,commonStart,commonEnd]);
      const q=r.rows[0]||{};
      common[key]={opened:Number(q.opened||0),closed:Number(q.closed||0),closed7d:Number(q.closed_7d||0),activeDays:Number(q.active_days||0)};
    }
  }
  return {
    coverageComplete:true,source:"POSTGRES_AGGREGATE",generatedAt:new Date().toISOString(),
    ledgers:out,
    commonWindow:Number.isFinite(commonStart)&&Number.isFinite(commonEnd)&&commonEnd>commonStart
      ? {start:new Date(commonStart).toISOString(),end:new Date(commonEnd).toISOString(),days:(commonEnd-commonStart)/86400000,ledgers:common}
      : null
  };
}
async function researchAnalytics(){
  if(!pool())return {schemaVersion:"8.43-ALPHA-ATTRIBUTION-V1",researchOnly:true,executionImpact:false,source:"NO_DATABASE",generatedAt:new Date().toISOString(),ledgers:{}};
  const [baseline,shadow,challenger,challengerV3,regime,alphaLab]=await Promise.all([
    stateGet("paper"),stateGet("shadow_v1"),stateGet("challenger_v2"),stateGet("challenger_v3"),stateGet("regime_v1"),stateGet("alpha_lab_r43")
  ]);
  return {...researchComparison({baseline,shadow,challenger,challengerV3,regime,alphaLab}),source:"POSTGRES_STATE"};
}
function portfolioHistoryRangeMs(raw){
  const key=String(raw||'1d').toLowerCase();
  return ({'1d':86400000,'1w':7*86400000,'1m':30*86400000,'6m':183*86400000,'1y':366*86400000})[key]||86400000;
}

function marketFeedCoreReceipt(snapshot,minRows){
  const ageRaw=Number(snapshot?.ageMs),fetchedRaw=Number(snapshot?.fetchedAt),rowCount=Array.isArray(snapshot?.rows)?snapshot.rows.length:0;
  const ageMs=Number.isFinite(ageRaw)?Math.max(0,ageRaw):null,fetchedAt=Number.isFinite(fetchedRaw)?fetchedRaw:null;
  return{
    ok:snapshot?.ok===true,
    status:Number(snapshot?.status)||null,
    cache:String(snapshot?.cache||'NONE'),
    ageMs,
    source:String(snapshot?.source||''),
    transport:String(snapshot?.transport||''),
    fetchedAt,
    rowCount,
    minimumRows:minRows,
    sufficientRows:rowCount>=minRows,
    error:snapshot?.ok===true?null:String(snapshot?.error||'market_feed_unavailable')
  };
}
function marketFeedCoreSummary(probes={}){
  const intervals=Object.fromEntries(Object.entries(probes).map(([key,{snapshot,minRows}])=>[key,marketFeedCoreReceipt(snapshot,minRows)]));
  const rows=Object.values(intervals),ages=rows.map(x=>x.ageMs).filter(Number.isFinite);
  const ready=rows.length===4&&rows.every(x=>x.ok&&x.sufficientRows&&Number.isFinite(x.ageMs)&&x.ageMs<=90*1000);
  return{
    ready,
    freshnessLimitMs:90*1000,
    oldestAgeMs:ages.length?Math.max(...ages):null,
    intervals
  };
}

function proxy(req,res,origin){
  const headers={...req.headers,host:`127.0.0.1:${INTERNAL_PORT}`};
  delete headers.origin;
  const p=http.request({
    hostname:"127.0.0.1",port:INTERNAL_PORT,path:req.url,method:req.method,headers
  },up=>{
    const h={...up.headers};
    for(const k of Object.keys(h))if(k.toLowerCase().startsWith("access-control-"))delete h[k];
    h["cache-control"]="no-store";
    h["vary"]="Origin";
    h["x-content-type-options"]="nosniff";
    if(origin)h["access-control-allow-origin"]=origin;
    res.writeHead(up.statusCode||502,h);
    up.pipe(res);
  });
  p.setTimeout(15000,()=>p.destroy(new Error("upstream_timeout")));
  p.on("error",e=>{
    if(res.headersSent){res.destroy();return}
    const timeout=String(e?.message||e)==="upstream_timeout";
    writeJson(res,timeout?504:502,{error:timeout?"upstream_timeout":"upstream_unavailable"},origin||"");
  });
  req.pipe(p);
}

const originalPort=process.env.PORT;
process.env.PORT=String(INTERNAL_PORT);
await import("./server.js");
process.env.PORT=originalPort==null?String(EXTERNAL_PORT):originalPort;

const migration=await migrateStaticDashboardOnce();
console.log("[GATEWAY] private dashboard migration",migration);
if(READ_AUTH_SOURCE==="MISSING_ENV")console.error("[GATEWAY] MERIDIAN_READ_TOKEN_SHA256 missing; protected reads fail closed");
if(READ_AUTH_SOURCE==="INVALID_ENV")console.error("[GATEWAY] MERIDIAN_READ_TOKEN_SHA256 is invalid; protected reads fail closed");

const server=http.createServer(async(req,res)=>{
  try{
    const u=new URL(req.url,`http://${req.headers.host||"localhost"}`);
    const origin=allowOrigin(req);
    if(writeReportRouteEarlyResponse(req,res,origin,{corsPreflight,writeJson}))return;
    if(req.method==="OPTIONS")return corsPreflight(req,res,origin);
    if(origin===null)return writeJson(res,403,{error:"origin_not_allowed"});
    const reportController=new AbortController();
    const abortReport=()=>reportController.abort();
    const abortReportOnClose=()=>{if(!res.writableEnded)abortReport();};
    req.once("aborted",abortReport);
    res.once("close",abortReportOnClose);
    if(req.aborted||res.destroyed)abortReport();
    let reportRoute;
    let spotPaperReportRoute;
    let spotPaperHost8hReportRoute;
    let spotPaperPairedReportRoute;
    let spotPaperPairedProgressRoute;
    try{
      reportRoute=await handleReportGatewayRequest(req,{
        config:PAPER_REPORT_CONFIG,
        getStore:paperReportStore,
        authorizedRead,
        signal:reportController.signal
      });
      if(!reportRoute){
        spotPaperReportRoute=await handleSpotPaperReportGatewayRequest(req,{
          config:SPOT_PAPER_REPORT_CONFIG,
          getStore:spotPaperReportStore,
          authorizedRead,
          signal:reportController.signal
        });
      }
      if(!reportRoute&&!spotPaperReportRoute){
        spotPaperHost8hReportRoute=await handleSpotPaperHost8hReportGatewayRequest(req,{
          config:SPOT_PAPER_HOST8H_REPORT_CONFIG,
          getStore:spotPaperHost8hReportStore,
          authorizedRead,
          signal:reportController.signal
        });
      }
      if(!reportRoute&&!spotPaperReportRoute&&!spotPaperHost8hReportRoute){
        spotPaperPairedReportRoute=await handleSpotPaperPairedReportGatewayRequest(req,{
          config:SPOT_PAPER_PAIRED_REPORT_CONFIG,
          getStore:spotPaperPairedReportStore,
          authorizedRead,
          signal:reportController.signal
        });
      }
      if(!reportRoute&&!spotPaperReportRoute&&!spotPaperHost8hReportRoute&&!spotPaperPairedReportRoute){
        spotPaperPairedProgressRoute=await handleSpotPaperPairedProgressGatewayRequest(req,{
          config:SPOT_PAPER_PAIRED_PROGRESS_CONFIG,
          getStore:spotPaperPairedProgressStore,
          authorizedRead,
          signal:reportController.signal
        });
      }
    }finally{
      req.removeListener("aborted",abortReport);
      res.removeListener("close",abortReportOnClose);
    }
    if(reportRoute){
      return writeReportRouteResponse(req,res,reportRoute,origin,writeJson);
    }
    if(spotPaperReportRoute){
      return writeSpotPaperReportRouteResponse(req,res,spotPaperReportRoute,origin,writeJson);
    }
    if(spotPaperHost8hReportRoute){
      return writeSpotPaperHost8hReportRouteResponse(
        req,res,spotPaperHost8hReportRoute,origin,writeJson
      );
    }
    if(spotPaperPairedReportRoute){
      return writeSpotPaperPairedReportRouteResponse(
        req,res,spotPaperPairedReportRoute,origin,writeJson
      );
    }
    if(spotPaperPairedProgressRoute){
      return writeSpotPaperPairedProgressRouteResponse(
        req,res,spotPaperPairedProgressRoute,origin,writeJson
      );
    }
    if (req.method === "GET" && u.pathname === "/api/private/paper-advisor") {
      if (!authorizedRead(req)) return writeJson(res,401,{error:"read_token_required"},origin||"");
      try {
        return writeJson(res,200,await latestPilotReport(),origin||"");
      } catch {
        return writeJson(res,503,{error:"pilot_report_unavailable"},origin||"");
      }
    }
    if(req.method==="GET"&&u.pathname==="/gateway-health"){
      const identity={
        ok:true,version:String(RELEASE.version||RELEASE.ui||""),buildId:String(RELEASE.buildId||""),terminalBuild:String(RELEASE.terminalBuild||""),engine:String(RELEASE.engine||""),ruleset:String(RELEASE.ruleset||""),deploymentSha:DEPLOYMENT_SHA||null,uptimeSec:Math.floor(process.uptime()),internalPort:INTERNAL_PORT,fibClock:fibClock.status,strategyClocks:Object.fromEntries(strategyClocks.map(([name,clock])=>[name,clock.status])),
      };
      const diagnosticAccess=authorizedRead(req);
      if(!diagnosticAccess&&!u.searchParams.has("smoke")){
        const present=await pool()?.query("SELECT 1 FROM meridian_state WHERE key=$1 LIMIT 1",[PRIVATE_STATE_KEY]);
        return writeJson(res,200,{...identity,privateData:Boolean(present?.rowCount)},origin||"");
      }
      const [current,shareState,m15,h1,h4,d1]=await Promise.all([
        stateGet(PRIVATE_STATE_KEY),
        diagnosticAccess?stateGet(ASSET_WATCH_SHARE_STATE_KEY):null,
        marketKlinesSnapshot({symbol:'BTC',interval:'15m',limit:180}),
        marketKlinesSnapshot({symbol:'BTC',interval:'1h',limit:200}),
        marketKlinesSnapshot({symbol:'BTC',interval:'4h',limit:240}),
        marketKlinesSnapshot({symbol:'BTC',interval:'1d',limit:240})
      ]);
      const account=current?.pionexAccount||{},accountSync=current?.pionexAccountSync||{},botSync=current?.pionexBotSync||{},marketFeedCore=marketFeedCoreSummary({
        '15m':{snapshot:m15,minRows:20},
        '1h':{snapshot:h1,minRows:61},
        '4h':{snapshot:h4,minRows:101},
        '1d':{snapshot:d1,minRows:211}
      });
      const basicHealth={...identity,
        privateData:!!current,privateReadConfigured:/^[a-f0-9]{64}$/.test(READ_TOKEN_HASH),privateReadAuthSource:READ_AUTH_SOURCE,privateWriteConfigured:/^[a-f0-9]{64}$/.test(WRITE_TOKEN_HASH),
        pionexReadConfigured:PIONEX_READ_CONFIGURED,pionexBotReadConfigured:PIONEX_BOT_READ_CONFIGURED,okxPortfolioAuthorityConfigured:OKX_PORTFOLIO_AUTHORITY_CONFIGURED,
        marketFeedCore
      };
      if(!diagnosticAccess)return writeJson(res,200,basicHealth,origin||"");
      return writeJson(res,200,{
        ...basicHealth,
        assetWatchShareConfigured:assetWatchShareEnabled(shareState),
        pionexAccountStatus:String(accountSync.status||"UNKNOWN"),
        pionexAccountLastSuccessAt:accountSync.lastSuccessAt||null,
        pionexFuturesPositionCount:Array.isArray(account.futuresPositions)?account.futuresPositions.length:0,
        pionexWalletStatus:String(account.walletStatus||"UNKNOWN"),
        pionexWalletBotCategoryCount:Number(account?.wallet?.botCategoryCount)||0,
        pionexWalletBotReportedCount:Number(account?.wallet?.botReportedCount)||0,
        pionexWalletBotListCount:Number(account?.wallet?.botListCount)||0,
        pionexWalletBotEntryCount:Number(account?.wallet?.botEntryCount)||0,
        pionexWalletBuOrderTypeCounts:account?.wallet?.botBuOrderTypeCounts||{},
        pionexWalletCateTypeCounts:account?.wallet?.botCateTypeCounts||{},
        pionexWalletBotDetailCandidateCount:Number(account?.walletBotProbe?.candidateCount)||0,
        pionexWalletBotDetailSuccessCount:Number(account?.walletBotProbe?.successCount)||0,
        pionexWalletBotDetailFailureCount:Number(account?.walletBotProbe?.failureCount)||0,
        pionexWalletRiskRows:Number(account?.walletBotRisk?.botCount)||0,
        pionexWalletRiskSupportedRows:Number(account?.walletBotRisk?.supportedRows)||0,
        pionexWalletRiskDetailsComplete:account?.walletBotRisk?.detailsComplete===true,
        pionexWalletRiskRejectedCount:Number(account?.walletBotRisk?.rejectedCount)||0,
        pionexWalletRiskRejectReasonCounts:account?.walletBotRisk?.rejectReasonCounts||{},
        pionexWalletRiskStatusCounts:account?.walletBotRisk?.statusCounts||{},
        pionexWalletRiskTrendCounts:account?.walletBotRisk?.trendCounts||{},
        pionexWalletRiskTypePassCount:Number(account?.walletBotRisk?.typePassCount)||0,
        pionexWalletRiskStatusPassCount:Number(account?.walletBotRisk?.statusPassCount)||0,
        pionexWalletRiskSymbolPassCount:Number(account?.walletBotRisk?.symbolPassCount)||0,
        pionexWalletRiskSidePassCount:Number(account?.walletBotRisk?.sidePassCount)||0,
        pionexWalletRiskAllStagePassCount:Number(account?.walletBotRisk?.allStagePassCount)||0,
        pionexWalletRiskPnlUsdRows:Number(account?.walletBotRisk?.pnlUsdRows)||0,
        pionexWalletRiskWalletProfitRows:Number(account?.walletBotRisk?.walletProfitRows)||0,
        pionexWalletRiskPnlSourceCounts:account?.walletBotRisk?.pnlSourceCounts||{},
        pionexWalletRiskBaseClassCounts:account?.walletBotRisk?.baseClassCounts||{},
        pionexWalletRiskQuoteClassCounts:account?.walletBotRisk?.quoteClassCounts||{},
        pionexWalletRiskMissingBaseCount:Number(account?.walletBotRisk?.missingBaseCount)||0,
        pionexWalletRiskDetailEnvelopeFields:Array.isArray(account?.walletBotRisk?.detailEnvelopeFields)?account.walletBotRisk.detailEnvelopeFields.slice(0,40):[],
        pionexWalletRiskDetailBotDataFields:Array.isArray(account?.walletBotRisk?.detailBotDataFields)?account.walletBotRisk.detailBotDataFields.slice(0,80):[],
        pionexWalletSuccessBuOrderTypeCounts:account?.walletBotProbe?.successBuOrderTypeCounts||{},
        pionexWalletSuccessCateTypeCounts:account?.walletBotProbe?.successCateTypeCounts||{},
        pionexWalletBotCategories:Array.isArray(account?.wallet?.botCategories)?account.wallet.botCategories.slice(0,12).map(x=>({
          type:String(x?.type||""),
          count:Number.isFinite(Number(x?.count))?Number(x.count):null,
          listCount:Number(x?.listCount)||0,
          entryFields:Array.isArray(x?.entryFields)?x.entryFields.slice(0,20):[]
        })):[],
        pionexBotStatus:String(botSync.status||"UNKNOWN"),
        pionexBotListRows:Number(botSync?.diagnostics?.listRows)||0,
        migration
      },origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/write-check"){
      if(!authorizedWrite(req))return writeJson(res,401,{error:"write_token_required"},origin||"");
      const current=await stateGet(PRIVATE_STATE_KEY);
      return writeJson(res,200,{
        ok:true,
        writeAuthorized:true,
        databaseConfigured:!!DATABASE_URL,
        databaseReachable:!!pool(),
        privateData:!!current,
        currentRevision:Number.isInteger(current?.privateRevision)?current.privateRevision:0,
        writeEndpoint:"/api/private/dashboard-update",
        holdingsSyncEndpoint:"/api/private/holdings-sync"
      },origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/write-check"){
      let body;
      try{body=await readJsonBody(req,8192);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      if(!authorizedWriteToken(body?.writeToken))return writeJson(res,401,{error:"write_token_required"},origin||"");
      const current=await stateGet(PRIVATE_STATE_KEY);
      return writeJson(res,200,{
        ok:true,
        writeAuthorized:true,
        authTransport:"json_body",
        databaseConfigured:!!DATABASE_URL,
        databaseReachable:!!pool(),
        privateData:!!current,
        currentRevision:Number.isInteger(current?.privateRevision)?current.privateRevision:0,
        writeEndpoint:"/api/private/dashboard-update",
        holdingsSyncEndpoint:"/api/private/holdings-sync"
      },origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/pionex-multi-confirmations"){
      if(!authorizedRead(req)||!authorizedWrite(req))return writeJson(res,401,{error:"write_authorization_required"},origin||"");
      let body;
      try{body=await readJsonBody(req,32768);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const current=await stateGet(PRIVATE_STATE_KEY);
      if(!current)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const original=JSON.stringify(current);
      const result=confirmMultiTerms(current,body);
      if(!result.ok)return writeJson(res,result.status,{error:result.error},origin||"");
      const saved=await pool().query("UPDATE meridian_state SET value=$2::jsonb,updated_at=now() WHERE key=$1 AND value=$3::jsonb",
        [PRIVATE_STATE_KEY,JSON.stringify(current),original]);
      if(saved.rowCount!==1)return writeJson(res,409,{error:"snapshot_changed"},origin||"");
      return writeJson(res,200,{ok:true,count:result.count},origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/ledger-snapshot"){
      if(!authorizedRead(req)||!authorizedWrite(req))return writeJson(res,401,{error:"ledger_write_authorization_required"},origin||"");
      let body;
      try{body=await readJsonBody(req,32768);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const current=await stateGet(PRIVATE_STATE_KEY);
      if(!current)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const result=await saveLedgerManualSnapshot({db:pool(),key:PRIVATE_STATE_KEY,current,body});
      return writeJson(res,result.ok?200:result.status||400,result,origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/holdings-sync"){
      let body;
      try{body=await readJsonBody(req,32768);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const tokenFromHeader=writeToken(req);
      const tokenFromBody=String(body?.writeToken||"").trim();
      if(!(authorizedWriteToken(tokenFromHeader)||authorizedWriteToken(tokenFromBody))){
        return writeJson(res,401,{error:"write_token_required"},origin||"");
      }
      const current=await stateGet(PRIVATE_STATE_KEY);
      if(!current)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const merged=mergeVenueHoldings(current,body?.holdingsText);
      if(!merged.ok)return writeJson(res,400,{error:merged.error,row:merged.row,item:merged.item,venue:merged.venue},origin||"");
      const receipt={
        ok:true,
        dryRun:!!body?.dryRun,
        revision:merged.nextRevision,
        previousRevision:merged.currentRevision,
        venues:merged.venues,
        holdingCount:merged.holdingCount,
        updatedAt:merged.data.privateUpdatedAt
      };
      if(body?.dryRun)return writeJson(res,200,receipt,origin||"");
      await stateSet(PRIVATE_STATE_KEY,merged.data);
      return writeJson(res,200,receipt,origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/dashboard-update"){
      let body;
      try{body=await readJsonBody(req);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const tokenFromHeader=writeToken(req);
      const tokenFromBody=String(body?.writeToken||"").trim();
      if(!(authorizedWriteToken(tokenFromHeader)||authorizedWriteToken(tokenFromBody))){
        return writeJson(res,401,{error:"write_token_required"},origin||"");
      }
      const current=await stateGet(PRIVATE_STATE_KEY);
      if(!current)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const merged=mergePrivateDashboard(current,body);
      if(!merged.ok){
        const code=merged.error==="revision_conflict"?409:400;
        return writeJson(res,code,{error:merged.error,currentRevision:merged.currentRevision,forbidden:merged.forbidden,section:merged.section},origin||"");
      }
      const receipt=privateDashboardPublicReceipt(merged,{dryRun:body.dryRun});
      if(body.dryRun)return writeJson(res,200,receipt,origin||"");
      await stateSet(PRIVATE_STATE_KEY,merged.data);
      return writeJson(res,200,receipt,origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/portfolio-authority"){
      if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
      let body;
      try{body=await readJsonBody(req,8192);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const current=await stateGet(PRIVATE_STATE_KEY);
      if(!current)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const reviewed=body?.action==="confirm_ledger_reviewed";
      const merged=reviewed
        ?await confirmReviewedLedger({db:pool(),key:PRIVATE_STATE_KEY,current,body})
        :reconcilePortfolioAuthority(current,body);
      if(!merged.ok)return writeJson(res,merged.status||400,{error:merged.error,currentRevision:merged.currentRevision},origin||"");
      if(!reviewed)await stateSet(PRIVATE_STATE_KEY,merged.data);
      let history=null;
      try{history=await capturePortfolioHistoryOnce({db:pool(),data:merged.data,dedupeMs:0})}
      catch(e){history={ok:false,reason:String(e?.message||e)}}
      return writeJson(res,200,portfolioAuthorityReceipt(merged,history),origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/private/asset-watch-share"){
      if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
      let body;
      try{body=await readJsonBody(req,8192);}catch(e){
        if(e?.code==="BODY_TOO_LARGE")return writeJson(res,413,{error:"request_body_too_large"},origin||"");
        if(e?.code==="INVALID_JSON")return writeJson(res,400,{error:"invalid_json"},origin||"");
        throw e;
      }
      const action=String(body?.action||"rotate").trim().toLowerCase();
      if(action==="revoke"){
        const current=await stateGet(ASSET_WATCH_SHARE_STATE_KEY);
        const next=revokeAssetWatchShareState(current);
        await stateSet(ASSET_WATCH_SHARE_STATE_KEY,next);
        return writeJson(res,200,{ok:true,enabled:false,scope:next.scope,revokedAt:next.revokedAt},origin||"");
      }
      if(action!=="rotate")return writeJson(res,400,{error:"invalid_asset_watch_share_action"},origin||"");
      const issued=createAssetWatchShareToken();
      const next=rotateAssetWatchShareState(await stateGet(ASSET_WATCH_SHARE_STATE_KEY),{tokenHash:issued.tokenHash});
      await stateSet(ASSET_WATCH_SHARE_STATE_KEY,next);
      return writeJson(res,200,{
        ok:true,
        enabled:true,
        scope:next.scope,
        createdAt:next.createdAt,
        shareToken:issued.token,
        sharePath:"/api/private/asset-watch?share="+encodeURIComponent(issued.token),
        note:"Token is returned once and is not stored in plaintext. Rotate or revoke to invalidate it."
      },origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/asset-watch"&&await authorizedAssetWatchShare(u)){
      const data=await stateGet(PRIVATE_STATE_KEY);
      if(!data)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      return writeJson(res,200,buildAssetWatchApiSnapshot(data),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/asset-watch/live-mirror"){
      const data=await stateGet(PRIVATE_STATE_KEY);
      if(!data)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const shareState=await stateGet(ASSET_WATCH_SHARE_STATE_KEY);
      if(!assetWatchShareEnabled(shareState))return writeJson(res,503,{error:"asset_watch_share_not_configured"},origin||"");
      const snapshot=buildAssetWatchApiSnapshot(data,{preferOverwrite:true});
      const envelope=encryptAssetWatchMirror(snapshot,shareState.tokenHash);
      return writeJson(res,200,envelope,origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/asset-watch/github-oidc-mirror"){
      const verified=await verifyGithubActionsOidc(bearer(req));
      if(!verified.ok)return writeJson(res,401,{error:"github_oidc_required",reason:String(verified.reason||"unknown")},origin||"");
      const data=await stateGet(PRIVATE_STATE_KEY);
      if(!data)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      const shareState=await stateGet(ASSET_WATCH_SHARE_STATE_KEY);
      if(!assetWatchShareEnabled(shareState))return writeJson(res,503,{error:"asset_watch_share_not_configured"},origin||"");
      const snapshot=buildAssetWatchApiSnapshot(data,{preferOverwrite:true});
      const envelope=encryptAssetWatchMirror(snapshot,shareState.tokenHash);
      return writeJson(res,200,envelope,origin||"");
    }
    if(isProtected(u.pathname)&&!authorizedRead(req)){
      return writeJson(res,401,{error:"read_token_required"},origin||"");
    }
    if(u.pathname==="/api/private/scalpers"){
      if(req.method!=="GET")return writeJson(res,405,{error:"read_only"},origin||"");
      try{return writeJson(res,200,await readScalpers(),origin||"");}
      catch{return writeJson(res,503,{error:"scalpers_unavailable"},origin||"");}
    }
    if(u.pathname.startsWith("/api/private/native-push/")){
      const [code,body]=await nativePushRoute(req,u.pathname,pool(),readJsonBody);
      return writeJson(res,code,body,origin||"");
    }
    if(u.pathname.startsWith("/api/private/liquidation-push/")){
      const [code,body]=await liquidationPushRoute(req,u.pathname,pool(),readJsonBody);
      return writeJson(res,code,body,origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/paper-execution-audit-v2"){
      if(!pool())return writeJson(res,503,{error:"paper_audit_database_unavailable"},origin||"");
      return writeJson(res,200,await buildPaperExecutionAuditExport(stateGet),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/market-klines"){
      const snapshot=await marketKlinesSnapshot({
        symbol:u.searchParams.get("symbol"),
        interval:u.searchParams.get("interval"),
        limit:u.searchParams.get("limit")
      });
      return writeJson(res,snapshot.status|| (snapshot.ok?200:502),snapshot,origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/asset-watch"){
      const data=await stateGet(PRIVATE_STATE_KEY);
      if(!data)return writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
      return writeJson(res,200,buildAssetWatchApiSnapshot(data),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/dashboard"){
      const data=await stateGet(PRIVATE_STATE_KEY);
      return data?writeJson(res,200,{private:true,data},origin||""):writeJson(res,503,{error:"private_dashboard_unavailable"},origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/pionex-fills"){
      if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
      const market=u.searchParams.get("market"),symbol=u.searchParams.get("symbol")||"";
      if(!["spot","futures"].includes(market)||!/^[A-Z0-9]{1,20}_[A-Z0-9]{1,12}(?:_PERP)?$/.test(symbol))
        return writeJson(res,400,{error:"invalid_pair"},origin||"");
      try{
        const result=await pionexReadGet(market==="spot"?"/api/v1/trade/fills":"/uapi/v1/trade/fills",{symbol},{
          apiKey:process.env.PIONEX_READ_API_KEY||process.env.PIONEX_API_KEY,
          apiSecret:process.env.PIONEX_READ_API_SECRET||process.env.PIONEX_API_SECRET});
        if(!Array.isArray(result.data?.fills))throw Error("missing fills");
        const fills=result.data.fills.slice(0,100).map(f=>{
          if(f.symbol!==symbol||!["BUY","SELL"].includes(f.side)||!Number.isSafeInteger(f.timestamp)||
             ![f.price,f.size,f.fee].every(x=>typeof x==="string"&&/^-?[0-9]+(?:\.[0-9]+)?$/.test(x))||
             typeof f.feeCoin!=="string")throw Error("invalid fill");
          return {side:f.side,price:f.price,size:f.size,fee:f.fee,feeCoin:f.feeCoin,timestamp:f.timestamp};
        });
        return writeJson(res,200,{private:true,market,symbol,fills},origin||"");
      }catch{return writeJson(res,502,{error:"pionex_fills_unavailable"},origin||"");}
    }
    if(req.method==="GET"&&u.pathname==="/api/private/command-history"){
      if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
      if(!commandArchive)return writeJson(res,503,{error:"history_unavailable"},origin||"");
      return writeJson(res,200,await commandArchive.read(),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/pionex-history"){
      return writeJson(res,200,await readPionexHistory(pool(),{rangeMs:portfolioHistoryRangeMs(u.searchParams.get("range"))}),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/private/portfolio-history"){
      // Existing protected path. A login must not fetch a week of private history.
      if(req.headers.accept==="application/vnd.meridian.access+json"){
        if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
        return writeJson(res,200,{verified:true},origin||"");
      }
      const range=u.searchParams.get('range');
      if(req.headers.accept==='application/vnd.meridian.wealth-v1+json'&&['1w','1m'].includes(range)){
        if(!authorizedRead(req))return writeJson(res,401,{error:"read_token_required"},origin||"");
        try{
          const chart=await readWealth(pool(),portfolioHistoryRangeMs(range));
          if(chart.points.length)return writeJson(res,200,chart,origin||"");
        }catch{console.error('[WEALTH_USD_V1] READ_UNAVAILABLE')}
      }
      return writeJson(res,200,await readPortfolioHistory(pool(),{rangeMs:portfolioHistoryRangeMs(u.searchParams.get('range')),limit:2200}),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/activity-summary"){
      return writeJson(res,200,await activitySummary(),origin||"");
    }
    if(req.method==="GET"&&u.pathname==="/api/research-analytics"){
      return writeJson(res,200,await researchAnalytics(),origin||"");
    }
    if(req.method==="POST"&&u.pathname==="/api/backtests"){
      return proxy(req,res,origin||"");
    }
    if(PUBLIC_PATHS.has(u.pathname)||u.pathname.startsWith("/api/")){
      return proxy(req,res,origin||"");
    }
    return proxy(req,res,origin||"");
  }catch(e){return writeJson(res,500,{error:String(e?.message||e)});}
});
const commandArchive=DATABASE_URL?commandHistory(pool(),()=>stateGet(PRIVATE_STATE_KEY)):null;
if(commandArchive){
  void commandArchive.capture();
  setInterval(commandArchive.capture,60000).unref();
}
const fibClock = createFibClock({
  db: pool(),
  enabled: process.env.MERIDIAN_OKX_FIB_CLOCK_ENABLED !== 'false',
  token: process.env.MERIDIAN_GITHUB_FIB_DISPATCH_TOKEN || process.env.MERIDIAN_GITHUB_ASSET_WATCH_TOKEN
});
const strategyClocks = companionSchedules.map(schedule => [schedule.workflow, createFibClock({
  db: pool(), schedule,
  enabled: process.env.MERIDIAN_STRATEGY_CLOCK_ENABLED !== 'false',
  token: process.env.MERIDIAN_GITHUB_FIB_DISPATCH_TOKEN || process.env.MERIDIAN_GITHUB_ASSET_WATCH_TOKEN
})]);
for (const clock of [fibClock, ...strategyClocks.map(([,clock]) => clock)]) {
  void clock.tick();
  setInterval(clock.tick, 15_000).unref();
}
server.listen(EXTERNAL_PORT,"0.0.0.0",()=>console.log(`[GATEWAY] MERIDIAN ${String(RELEASE.version||RELEASE.ui||"?")} / ${String(RELEASE.buildId||"?")} on :${EXTERNAL_PORT} -> internal :${INTERNAL_PORT}`));

// One internal readiness probe. Never log the account data or credentials.
setTimeout(()=>readScalpers().then(data=>{
  console.info('[SCALPER] S1 S2 S3 paper status, age seconds',Math.round(Date.now()/1000-data.asof),data.error?'halted':'ok');
}).catch(()=>console.warn('[SCALPER] private status unavailable')),8000).unref();

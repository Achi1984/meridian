import {dispatchLiquidationPush,pushFailure} from './pionex-liquidation-push.js';
import {dispatchNativePush} from './native-push.js';
import {assessPionexLiquidation} from './pionex-liquidation-risk.js';
import {syncMultiConfirmations,compareMultiReferences} from './pionex-multi-confirmation.js';
import {dispatchAssetWatchMirror} from './asset-watch-runtime-dispatch.js';
import {readPositionStops} from './pionex-stop-evidence.js';
import pg from 'pg';
import {pionexReadGet} from './pionex-read-client.js';
import {PIONEX_FUTURES_GRID_DETAIL_PATH,mergePionexOrderDetail} from './pionex-bot-detail-read.js';
import {inspectPionexBotOrder,normalizePionexBotOrder} from './pionex-bot-auto-sync.js';
import {WALLET_SCOPE,safeScopeCount,safeScopeDiagnostics} from './asset-watch-scope.js';

const {Pool}=pg;
const PRIVATE_STATE_KEY='private_dashboard_v1';

function num(v){
  if(typeof v!=='number' && (typeof v!=='string' || !v.trim()))return null;
  const n=Number(v);
  return Number.isFinite(n)?n:null;
}
function text(v){const s=String(v??'').trim();return s||null}
function baseAsset(v){return String(v||'').toUpperCase().replace(/\.PERP$/,'').replace(/[-_/](USDT|USDC|USD)_?PERP$/,'').replace(/[-_/](USDT|USDC|USD)$/,'')||null}

export function normalizeSpotBalances(data={}){
  return (Array.isArray(data?.balances)?data.balances:[]).map(x=>({
    coin:text(x?.coin),
    free:num(x?.free),
    frozen:num(x?.frozen),
    source:'PIONEX_READ_API'
  })).filter(x=>x.coin);
}

export function normalizeFuturesBalances(data={}){
  const balances=(Array.isArray(data?.balances)?data.balances:[]).map(x=>({
    coin:text(x?.coin),
    free:num(x?.free),
    frozen:num(x?.frozen),
    debts:num(x?.debts),
    source:'PIONEX_FUTURES_READ_API'
  })).filter(x=>x.coin);
  const isolates=(Array.isArray(data?.isolates)?data.isolates:[]).map(x=>({
    symbol:text(x?.symbol),
    isolatedMode:text(x?.isolatedMode),
    balances:(Array.isArray(x?.balances)?x.balances:[]).map(b=>({
      coin:text(b?.coin),free:num(b?.free),frozen:num(b?.frozen),debts:num(b?.debts)
    })).filter(b=>b.coin)
  })).filter(x=>x.symbol);
  return {balances,isolates};
}

export function normalizeFuturesPositions(data={}){
  return (Array.isArray(data?.positions)?data.positions:[]).map(x=>({
    positionId:text(x?.positionId),
    symbol:text(x?.symbol),
    asset:baseAsset(x?.symbol),
    isolatedMode:text(x?.isolatedMode),
    riskState:text(x?.riskState),
    side:x?.positionSide==='BOTH'&&num(x?.netSize)!==0&&num(x?.netSize)!=null
      ?(num(x.netSize)>0?'LONG':'SHORT'):text(x?.positionSide),
    positionSide:text(x?.positionSide),
    netSize:num(x?.netSize),
    avgPrice:num(x?.avgPrice),
    unrealizedPnl:num(x?.unrealizedPnL),
    sizeLong:num(x?.sizeLong),
    sizeShort:num(x?.sizeShort),
    markPrice:num(x?.markPrice),
    initialMargin:num(x?.initialMargin),
    maintMargin:num(x?.maintMargin),
    liquidationPrice:num(x?.liquidationPrice),
    leverage:num(x?.leverage),
    createTime:num(x?.createTime),
    updateTime:num(x?.updateTime),
    source:'PIONEX_FUTURES_READ_API'
  })).filter(x=>x.symbol&&['LONG','SHORT'].includes(String(x.side||'').toUpperCase()));
}

function fieldNames(rows){
  const set=new Set();
  for(const row of Array.isArray(rows)?rows:[])if(row&&typeof row==='object'&&!Array.isArray(row))for(const k of Object.keys(row))set.add(String(k));
  return [...set].sort().slice(0,40);
}
function normalizeWalletPrices(prices={}){
  const out={};
  for(const [coin,row] of Object.entries(prices&&typeof prices==='object'?prices:{})){
    const symbol=String(coin||'').trim().toUpperCase();if(!symbol)continue;
    const priceInUsd=optionalWalletNumber(row?.priceInUsd),priceInBtc=optionalWalletNumber(row?.priceInBtc);
    if(priceInUsd!=null||priceInBtc!=null)out[symbol]={priceInUsd,priceInBtc};
  }
  return out;
}
// Wallet profit is optional: null, blanks and nonnumeric shapes are not zero.
function optionalWalletNumber(value){
  if(typeof value!=='number'&&typeof value!=='string')return null;
  if(typeof value==='string'&&!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(value.trim()))return null;
  const parsed=num(value);
  if(typeof value==='string'&&parsed===0&&/[1-9]/.test(value.trim().split(/[eE]/)[0]))return null;
  return parsed;
}
function pnlUnavailableReason(value,walletProfit,walletSource){
  if(Number.isFinite(value))return null;
  if(walletProfit==null)return 'USD_VALUE_MISSING';
  if(walletSource==='NO_WALLET_USD_PRICE')return 'WALLET_USD_PRICE_MISSING';
  if(walletSource==='NONE')return 'WALLET_PROFIT_UNIT_UNCONFIRMED';
  return 'USD_VALUE_MISSING';
}
function inverseWalletProfitUsd(wallet,row,walletPrices={}){
  const cate=String(wallet?.cateType||'').trim().toLowerCase(),token=String(wallet?.investmentToken||'').trim().toUpperCase(),symbol=String(row?.symbol||'').trim().toUpperCase(),profit=optionalWalletNumber(wallet?.profit);
  if(cate!=='inverse'||profit==null||!token||token!==symbol)return{value:null,token:token||null,source:'NONE'};
  const rawPx=walletPrices?.[token]?.priceInUsd,px=optionalWalletNumber(rawPx);
  if(!(px>0))return{value:null,token,source:'NO_WALLET_USD_PRICE'};
  const converted=profit*px;
  return{value:Number.isFinite(converted)&&!(converted===0&&profit!==0)?converted:null,token,source:'WALLET_PROFIT_X_PIONEX_WALLET_PRICE'};
}
function walletCategoryCount(value){
  if(typeof value!=='number'&&!(typeof value==='string'&&value===value.trim()&&/^(0|[1-9]\d*)$/.test(value)))return null;
  const count=Number(value);
  return Number.isSafeInteger(count)&&count>=0?count:null;
}
function normalizeWalletCategories(rows=[]){
  return (Array.isArray(rows)?rows:[]).map(x=>({
    type:text(x?.type),
    title:text(x?.title),
    totalInUsdt:num(x?.totalInUsdt),
    count:walletCategoryCount(x?.count),
    hasMore:x?.hasMore===true,
    listCount:Array.isArray(x?.list)?x.list.length:null,
    entryFields:fieldNames(x?.list),
    balanceCount:Array.isArray(x?.balances)?x.balances.length:0,
    positionCount:Array.isArray(x?.positions)?x.positions.length:0,
    balanceFields:fieldNames(x?.balances),
    positionFields:fieldNames(x?.positions)
  })).filter(x=>x.type||x.title||x.count!=null||x.listCount||x.balanceCount||x.positionCount);
}
function countBy(rows,key){
  const out={};
  for(const row of Array.isArray(rows)?rows:[]){
    const v=String(row?.[key]||'UNKNOWN').trim()||'UNKNOWN';
    out[v]=(out[v]||0)+1;
  }
  return out;
}
function recognizedWalletCategory(category){
  return ['TRADING_BOT','FUTURES_LITE','COPY_TRADE'].includes(String(category?.type||'').toUpperCase());
}
// Completeness is scoped to candidate-bearing categories, not wallet balances.
function excludedWalletSummary(category){
  const type=String(category?.type||'').toUpperCase();
  if(!['SPOT','ARBITRAGE'].includes(type)||!Array.isArray(category?.list)||
    walletCategoryCount(category?.count)===null||category?.hasMore!==false)return false;
  return category.list.every(row=>row&&typeof row==='object'&&!Array.isArray(row)&&
    !['buOrderId','buOrderType','botOrderId','botType','cateType','baseList'].some(key=>Object.hasOwn(row,key)));
}
function emptyLending(category){
  return String(category?.type||'').toUpperCase()==='LENDING'&&
    walletCategoryCount(category?.count)===0&&category?.hasMore===false&&
    (category.list===null||Array.isArray(category.list)&&category.list.length===0);
}
function verifiedWalletCategory(category){
  return recognizedWalletCategory(category)||excludedWalletSummary(category)||emptyLending(category)||
    category?.hasMore===false&&walletCategoryCount(category?.count)===0&&Array.isArray(category?.list)&&category.list.length===0;
}
function walletCategoryPaginationFailure(category){
  if(excludedWalletSummary(category)||emptyLending(category))return null;
  const count=walletCategoryCount(category?.count),list=category?.list;
  return count===null?'COUNT_INVALID':!Array.isArray(list)?'LIST_MISSING_OR_INVALID':
    count!==list.length?'COUNT_LIST_MISMATCH':category?.hasMore===true?'HAS_MORE':
    category?.hasMore!==false?'HAS_MORE_UNKNOWN':null;
}
function walletCategoryShape(detail){
  if(!Array.isArray(detail))return null;
  const index=detail.findIndex(category=>!verifiedWalletCategory(category));
  if(index<0)return null;
  return categoryShape(detail[index]);
}
function categoryShape(category){
  const kind=value=>value===undefined?'MISSING':value===null?'NULL':
    ['number','string','boolean'].includes(typeof value)?(typeof value).toUpperCase():'OTHER';
  const count=walletCategoryCount(category?.count);
  return {
    countKind:kind(category?.count),
    zeroVerified:count===null?null:count===0,
    listKind:Array.isArray(category?.list)?'ARRAY':category?.list===undefined?'MISSING':
      category.list===null?'NULL':'OTHER',
    listEmpty:Array.isArray(category?.list)?category.list.length===0:null,
    hasMoreFalse:typeof category?.hasMore==='boolean'?category.hasMore===false:null
  };
}
function walletCategoryFailureDiagnostics(detail){
  if(!Array.isArray(detail))return null;
  let scopeFailureCount=0,paginationFailureCount=0,firstScopeFailure=null,firstPaginationFailure=null;
  for(const category of detail){
    const count=walletCategoryCount(category?.count),list=category?.list;
    const type=String(category?.type||'').toUpperCase();
    const failure=reason=>({
      categoryClass:!type?'MISSING':['TRADING_BOT','FUTURES_LITE','COPY_TRADE','SPOT','ARBITRAGE','LENDING'].includes(type)?type:'OTHER',
      reason,...categoryShape(category),
      countMatchesList:count!==null&&Array.isArray(list)?count===list.length:null
    });
    if(!verifiedWalletCategory(category)){
      scopeFailureCount++;
      firstScopeFailure??=failure(Array.isArray(list)&&list.length>0||count>0
        ?'UNRECOGNIZED_NONEMPTY':'UNRECOGNIZED_UNVERIFIED');
    }
    const reason=walletCategoryPaginationFailure(category);
    if(reason){
      paginationFailureCount++;
      firstPaginationFailure??=failure(reason);
    }
  }
  return {scopeFailureCount:safeScopeCount(scopeFailureCount),
    paginationFailureCount:safeScopeCount(paginationFailureCount),firstScopeFailure,firstPaginationFailure};
}
function unrecognizedNonemptyCategoryCount(detail){
  if(!Array.isArray(detail))return null;
  let count=0;
  for(const category of detail){
    if(verifiedWalletCategory(category))continue;
    if(Array.isArray(category?.list)&&category.list.length>0||
      walletCategoryCount(category?.count)>0)count++;
    else return null;
  }
  return count;
}
function multiPositionTerms(row,detail){
  const data=detail?.buOrderData;
  const sides=new Set(), leverages=new Set();
  function addSide(value){
    const side=String(value??'').trim().toUpperCase();
    if(side==='LONG'||side==='SHORT')sides.add(side);
  }
  function addLeverage(value){
    const leverage=num(value);
    if(leverage>0)leverages.add(leverage);
  }
  for(const source of [row,detail,data]){
    addSide(source?.positionSide);
    addSide(source?.positionDirection);
    addLeverage(source?.leverage);
  }
  const asset=String(row?.investmentToken??'').trim().toUpperCase();
  const tokens=typeof row?.title==='string'?row.title.toUpperCase().trim().split(/\s+/):[];
  const multiplier=/^\d+(?:\.\d+)?[X×]$/;
  if(asset && tokens.includes(asset) && tokens.every(t=>t===asset||['COIN-M','USDT-M','PERP','LONG','SHORT'].includes(t)||multiplier.test(t))){
    for(const token of tokens){
      addSide(token);
      if(multiplier.test(token))addLeverage(token.slice(0,-1));
    }
  }
  return {...(sides.size>1||leverages.size>1?{termsConflict:true}:{}),positionSide:sides.size===1?[...sides][0]:null,leverage:leverages.size===1?[...leverages][0]:null};
}
const liteKeys=['profitToken','status','positionId','symbol','contractSymbol','positionSide','positionDirection',
  'liquidationPrice','markPrice','markPriceUpdateTime'];
function liteFields(row){
  return Object.fromEntries(liteKeys.filter(key=>row?.[key]!=null).map(key=>[key,row[key]]));
}
function nestedLite(row){
  const nested=row?.buOrderData;
  if(!nested)return null;
  return {buOrderId:nested.buOrderId,buOrderType:nested.buOrderType,...liteFields(nested)};
}

// Independent account read. A market or a matching amount is never an ID.
async function reconcileAccountDetail(rows,options,stats){
  stats.accountDetail='UNAVAILABLE';
  stats.detailMatches=0;
  try{
    const start=options.now();
    const response=await pionexReadGet('/uapi/v1/account/detail',{}, {...options,timeoutMs:5000});
    const positions=response.data?.positions,observedAt=response.timestamp??start;
    if(!Array.isArray(positions)){
      stats.accountDetail=response.data?.positions===null?'NULL_POSITIONS':'NO_POSITIONS_ARRAY';
      return;
    }
    if(!Number.isSafeInteger(observedAt)||observedAt>options.now()||options.now()-observedAt>900000){
      stats.accountDetail='STALE';return;
    }
    stats.accountDetail='OK';
    stats.detailPositions=positions.length;
    for(const row of rows){
      const ids=[row.liteRisk,row.liteNested,row.liteOrder?.fields,row.liteOrder?.nested]
        .map(x=>x?.positionId).filter(x=>typeof x==='string'&&x.trim());
      const matches=positions.filter(p=>p && (ids.includes(p.positionId) ||
        (p.buOrderType==='futures_lite' && p.buOrderId===row.buOrderId)));
      if(!matches.length)continue;
      const p=matches[0];
      if(matches.length!==1||typeof p.positionId!=='string'||!p.positionId.trim()||
         positions.filter(x=>x?.positionId===p.positionId).length!==1||
         (p.buOrderType!=null && p.buOrderType!=='futures_lite')||
         (p.buOrderId!=null && p.buOrderId!==row.buOrderId)||
         !['LONG','SHORT'].includes(p.positionSide)||!num(p.netSize)){
        row.liteConflict=true;continue;
      }
      row.liteAccount={...liteFields(p),observedAt,markPriceUpdateTime:p.markPriceUpdateTime??observedAt};
      stats.detailMatches++;
    }
  }catch(error){
    stats.accountDetail=/^pionex_read_http_[45][0-9]{2}$/.test(error?.message)?'HTTP_'+error.message.slice(-3):
      error?.message?.startsWith('pionex_read_api_')?'API_ERROR':error?.name==='TimeoutError'?'TIMEOUT':'UNAVAILABLE';
  }
}

// A failed grid lookup is normal for other products. Try the read-only list,
// without guessing a venue product filter. Never join on coin or direction.
async function supplementLite(wallet,options){
  const rows=wallet.botEntries.filter(r=>r.buOrderType==='futures_lite');
  if(!rows.length)return;
  const pending=rows.filter(r=>r.buOrderId);
  const stats={list:'NOT_NEEDED',matched:0};
  if(pending.length){
    const orders=[];
    let pageToken;
    try{
      for(let page=0;page<3;page++){
        const start=options.now();
        const response=await pionexReadGet('/api/v1/bot/orders',
          {status:'running',...(pageToken?{pageToken}:{})},{...options,timeoutMs:4000});
        if(response.data?.results===null)throw Error('null_list');
        if(!Array.isArray(response.data?.results))throw Error('missing_list');
        for(const order of response.data.results)
          if(order?.buOrderId && pending.some(r=>r.buOrderId===order.buOrderId))
            orders.push({order,observedAt:response.timestamp??start});
        pageToken=response.data.nextPageToken;
        if(!pageToken)break;
        if(typeof pageToken!=='string')throw Error('invalid_page');
      }
      stats.list=pageToken?'TRUNCATED':'COMPLETE';
      if(!pageToken)for(const row of pending){
        const matches=orders.filter(x=>x.order.buOrderId===row.buOrderId);
        if(matches.length>1){row.liteConflict=true;continue;}
        if(!matches.length)continue;
        const {order,observedAt}=matches[0];
        if(order.buOrderType!=='futures_lite' || [order.status,order.buOrderData?.status]
            .some(s=>s!=null && s!=='running')){row.liteConflict=true;continue;}
        row.liteOrder={observedAt,fields:liteFields(order),nested:nestedLite(order)};
        stats.matched++;
      }
    }catch(error){
      stats.list=error?.message==='null_list'?'NULL_RESULTS':error?.message==='missing_list'?'NO_RESULTS_ARRAY':
        /^pionex_read_http_\d{3}$/.test(error?.message)?'HTTP_ERROR':
        error?.message?.startsWith('pionex_read_api_')?'API_ERROR':'UNAVAILABLE';
    }
  }
  if(pending.length)await reconcileAccountDetail(pending,options,stats);
  // Aggregate presence only. No raw fields, instruments, IDs or prices in logs.
  const count=(...keys)=>rows.filter(r=>[r.liteRisk,r.liteNested,r.liteOrder?.fields,r.liteOrder?.nested,r.liteAccount]
    .some(source=>keys.some(k=>source?.[k]!=null))).length;
  return {...stats,contracts:count('symbol','contractSymbol'),sides:count('positionSide','positionDirection'),
    boundaries:count('liquidationPrice'),positionLinks:count('positionId'),alternateRiskFields:rows.filter(r=>r.liteAlt).length};
}

export function normalizeWalletBotEntries(detail=[],multiDetails=new Map()){
  const out=[];
  for(const category of Array.isArray(detail)?detail:[]){
    const categoryType=String(category?.type||'').toUpperCase();
    if(!recognizedWalletCategory(category))continue;
    for(const row of Array.isArray(category?.list)?category.list:[]){
      const buOrderId=text(row?.buOrderId);
      out.push({
        walletCategory:categoryType,
        buOrderId,
        buOrderType:text(row?.buOrderType),
        cateType:text(row?.cateType),
        baseList:Array.isArray(row?.baseList)?row.baseList.map(x=>text(x)).filter(Boolean):[],
        ...(String(row?.buOrderType).toLowerCase()==='futures_lite'?{
          dynamicMargin:row.dynamicMarginToken && row.dynamicMarginToken===row.investmentToken
            ?optionalWalletNumber(row.dynamicMargin):null,
          liteRisk:liteFields(row),liteNested:nestedLite(row),
          liteAlt:[row,row.buOrderData].some(obj=>Object.keys(obj??{}).some(k=>k!=='liquidationPrice' && /liquid|liqprice|bankrupt|riskprice|forcedclose/i.test(k))),
          ...multiPositionTerms(row,multiDetails.get(buOrderId)),
          profitToken:text(row?.profitToken)
        }:{}),
        investmentAmount:num(row?.investmentAmount),
        investmentToken:text(row?.investmentToken),
        profit:optionalWalletNumber(row?.profit),
        source:'PIONEX_WALLET_READ_API'
      });
    }
  }
  return out;
}
export async function probeWalletBotDetails(entries=[],{apiKey,apiSecret,fetchImpl=fetch,now=Date.now,delayMs=125,maxRows=50,paginationComplete=null,categoriesVerified=null,unrecognizedNonemptyCategoryCount=null,unverifiedCategoryShape=null,categoryDiagnostics=null}={}){
  const rows=Array.isArray(entries)?entries:[];
  if(rows.length>maxRows)throw new Error('pionex_wallet_bot_probe_row_limit');
  const details=[],failures=[];
  const seen=new Set();
  for(let i=0;i<rows.length;i++){
    const row=rows[i],id=String(row?.buOrderId||'').trim();
    if(!id||seen.has(id)){failures.push({buOrderId:id||null,reason:id?'duplicate_id':'missing_id'});continue;}
    seen.add(id);
    try{
      const requestedAt=now();
      const j=await pionexReadGet(PIONEX_FUTURES_GRID_DETAIL_PATH,{buOrderId:id},{apiKey,apiSecret,fetchImpl,now});
      const data=j?.data;
      if(!data||typeof data!=='object')throw new Error('detail_invalid');
      details.push({wallet:row,detail:data,...(row.buOrderType==='futures_lite'
        ?{observedAt:j.timestamp??requestedAt}:{})});
    }catch(e){
      failures.push({buOrderId:id,reason:String(e?.message||e).slice(0,120)});
    }
    if(i<rows.length-1&&delayMs>0)await new Promise(r=>setTimeout(r,delayMs));
  }
  return {
    paginationComplete,
    categoriesVerified,
    unrecognizedNonemptyCategoryCount,
    unverifiedCategoryShape,
    categoryDiagnostics,
    candidateCount:rows.length,
    successCount:details.length,
    failureCount:failures.length,
    buOrderTypeCounts:countBy(rows,'buOrderType'),
    cateTypeCounts:countBy(rows,'cateType'),
    successBuOrderTypeCounts:countBy(details.map(x=>x.wallet),'buOrderType'),
    successCateTypeCounts:countBy(details.map(x=>x.wallet),'cateType'),
    details,
    failures
  };
}

export function buildWalletBotRisk(probe={},iso=new Date().toISOString(),walletPrices={}){
  const details=Array.isArray(probe?.details)?probe.details:[],expected=Number(probe?.buOrderTypeCounts?.futures_grid)||0,detailSuccess=Number(probe?.successBuOrderTypeCounts?.futures_grid)||0,unsupported=Math.max(0,(Number(probe?.candidateCount)||0)-expected);
  const bots=[],rejected=[],seen=new Set(),statusCounts={},trendCounts={},rejectReasonCounts={},envelopeFields=new Set(),botDataFields=new Set(),baseClassCounts={},quoteClassCounts={},pnlSourceCounts={};
  let detailBasePresentCount=0,walletBaseFallbackCount=0,missingBaseCount=0,typePassCount=0,statusPassCount=0,symbolPassCount=0,sidePassCount=0,allStagePassCount=0,pnlUsdRows=0,walletProfitRows=0;
  const bump=(obj,key)=>{const k=String(key||'UNKNOWN');obj[k]=(obj[k]||0)+1;};
  const reject=reason=>{const r=String(reason||'unknown').slice(0,80);rejected.push({reason:r});bump(rejectReasonCounts,r);};
  for(const item of details){
    const wallet=item?.wallet||{},detail=item?.detail||{};
    if(String(wallet?.buOrderType||'')!=='futures_grid')continue;
    Object.keys(detail||{}).forEach(k=>envelopeFields.add(String(k)));
    Object.keys(detail?.buOrderData||{}).forEach(k=>botDataFields.add(String(k)));
    const id=String(wallet?.buOrderId||'').trim();
    if(!id||seen.has(id)){reject(id?'duplicate_id':'missing_id');continue;}
    seen.add(id);
    try{
      const directBase=String(detail?.base||'').trim(),walletBase=String(wallet?.baseList?.[0]||'').trim();
      if(directBase)detailBasePresentCount++;
      else if(walletBase)walletBaseFallbackCount++;
      else missingBaseCount++;
      const summary={
        buOrderType:'futures_grid',
        buOrderId:id,
        base:directBase||walletBase||null,
        quote:detail?.quote||wallet?.investmentToken||null,
        cateType:wallet?.cateType||detail?.cateType||detail?.buOrderData?.cateType||null,
        status:detail?.status||detail?.buOrderData?.status||'running',
        buOrderData:{}
      };
      const merged=mergePionexOrderDetail(summary,detail),d=merged?.buOrderData||{},status=String(d?.status||merged?.status||'UNKNOWN').trim().toLowerCase()||'unknown',trend=String(d?.trend||'UNKNOWN').trim().toLowerCase()||'unknown',check=inspectPionexBotOrder(merged);
      bump(statusCounts,status);bump(trendCounts,trend);bump(baseClassCounts,check.baseClass);bump(quoteClassCounts,check.quoteClass);
      if(check.typePass)typePassCount++;
      if(check.statusPass)statusPassCount++;
      if(check.symbolPass)symbolPassCount++;
      if(check.sidePass)sidePassCount++;
      if(check.typePass&&check.statusPass&&check.symbolPass&&check.sidePass)allStagePassCount++;
      const row=normalizePionexBotOrder(merged);
      if(!row){
        if(!String(merged?.base||'').trim())reject('missing_base');
        else if(!['long','short','no_trend'].includes(trend))reject('invalid_trend');
        else if(['destroy_grid','close_position','unlock_currency','canceled'].includes(status))reject('inactive_status');
        else reject('normalizer_rejected');
        continue;
      }
      const walletPnl=inverseWalletProfitUsd(wallet,row,walletPrices),detailPnl=row?.pnlUsd==null||row?.pnlUsd===''?null:num(row.pnlUsd),resolvedPnl=detailPnl!=null?detailPnl:walletPnl.value;
      const pnlSource=detailPnl!=null?'BOT_DETAIL_USD':walletPnl.source,walletProfit=optionalWalletNumber(wallet?.profit);
      if(walletProfit!=null)walletProfitRows++;
      if(resolvedPnl!=null)pnlUsdRows++;
      bump(pnlSourceCounts,pnlSource);
      const resolvedInvest=row?.investmentUsd==null||row?.investmentUsd===''?null:num(row.investmentUsd),detailPct=row?.totalProfitPct==null||row?.totalProfitPct===''?null:num(row.totalProfitPct),derivedPct=resolvedPnl!=null&&resolvedInvest>0?resolvedPnl/resolvedInvest*100:null;
      bots.push({...row,pnlUsd:resolvedPnl,pnlEvidence:detailPnl!=null?row.pnlEvidence:walletPnl.value!=null?'INVERSE_WALLET_USD_VALUE':null,pnlUnavailableReason:pnlUnavailableReason(resolvedPnl,walletProfit,walletPnl.source),totalProfitPct:detailPct??derivedPct,pnlSource,walletProfitNative:walletProfit,walletProfitToken:walletPnl.token,source:'PIONEX_WALLET_BOT_DETAIL'});
    }catch(e){reject(String(e?.message||e))}
  }
  const ids=new Set(bots.map(x=>String(x?.botOrderId||x?.id||'')));
  const unique=ids.size===bots.length,detailsComplete=expected>0&&detailSuccess===expected&&bots.length===expected&&rejected.length===0&&unique;
  const typeCounts=probe?.buOrderTypeCounts||{};
  const countsVerified=Object.values(typeCounts).every(value=>Number.isSafeInteger(value)&&value>=0)&&
    Object.values(typeCounts).reduce((sum,value)=>sum+value,0)===probe.candidateCount;
  const excludedRows=Number.isSafeInteger(typeCounts.futures_lite)?typeCounts.futures_lite:0;
  const exclusionsVerified=probe.categoriesVerified===true&&countsVerified&&Object.keys(typeCounts)
    .every(type=>['futures_grid','futures_lite'].includes(type))&&excludedRows===unsupported;
  const hasTypeCounts=probe.buOrderTypeCounts!=null&&typeof probe.buOrderTypeCounts==='object'&&
    !Array.isArray(probe.buOrderTypeCounts);
  const scopeDiagnostics=safeScopeDiagnostics({
    ...probe.categoryDiagnostics,
    categoriesVerified:probe.categoriesVerified,
    countsVerified:hasTypeCounts&&probe.candidateCount!=null?countsVerified:null,
    candidateCount:probe.candidateCount,
    unsupportedCount:Number.isSafeInteger(probe.candidateCount)&&probe.candidateCount>=0&&
      hasTypeCounts?unsupported:null,
    unrecognizedNonemptyCategoryCount:probe.unrecognizedNonemptyCategoryCount,
    unverifiedCategoryShape:probe.unverifiedCategoryShape,
    typeCounts:hasTypeCounts?{
      futures_grid:Object.hasOwn(typeCounts,'futures_grid')?typeCounts.futures_grid:0,
      futures_lite:Object.hasOwn(typeCounts,'futures_lite')?typeCounts.futures_lite:0,
      OTHER:Object.entries(typeCounts).filter(([type])=>!['futures_grid','futures_lite'].includes(type))
        .reduce((sum,[,count])=>Number.isSafeInteger(count)&&count>=0?sum+count:NaN,0)
    }:null
  });
  return {
    source:'PIONEX_WALLET_BOT_DETAIL',
    syncMode:'WALLET_BOT_DETAIL_FALLBACK',
    updatedAt:iso,
    snapshotAt:iso,
    apiRows:Number(probe?.candidateCount)||0,
    supportedRows:expected,
    detailRows:detailSuccess,
    unsupportedRows:unsupported,
    scopeDiagnostics,
    supportedScope:{
      schemaVersion:WALLET_SCOPE,botType:'futures_grid',
      exclusionsVerified,excludedRows,
      identityComplete:!probe.failures?.some(row=>['duplicate_id','missing_id'].includes(row.reason))
    },
    paginationComplete:probe.paginationComplete===true?true:probe.paginationComplete===false?false:null,
    normalizedRows:bots.length,
    detailsComplete,
    bots,
    botCount:bots.length,
    rejectedCount:rejected.length,
    rejectReasonCounts,
    statusCounts,
    trendCounts,
    typePassCount,
    statusPassCount,
    symbolPassCount,
    sidePassCount,
    allStagePassCount,
    pnlUsdRows,
    walletProfitRows,
    pnlSourceCounts,
    baseClassCounts,
    quoteClassCounts,
    detailBasePresentCount,
    walletBaseFallbackCount,
    missingBaseCount,
    detailEnvelopeFields:[...envelopeFields].sort().slice(0,40),
    detailBotDataFields:[...botDataFields].sort().slice(0,80),
    rejected
  };
}
export function normalizeWalletOverview(data={}){
  const bot=data?.botAccount||{},trader=data?.traderAccount||{};
  const botCategories=normalizeWalletCategories(bot?.detail);
  const traderCategories=normalizeWalletCategories(trader?.detail);
  const botEntries=normalizeWalletBotEntries(bot?.detail);
  return {
    totalInUsdt:num(data?.totalInUsdt),
    totalInBtc:num(data?.totalInBtc),
    prices:normalizeWalletPrices(data?.prices||{}),
    botAccountTotalInUsdt:num(bot?.totalInUsdt),
    traderAccountTotalInUsdt:num(trader?.totalInUsdt),
    botCategories,
    traderCategories,
    botEntries,
    botEntryCount:botEntries.length,
    botBuOrderTypeCounts:countBy(botEntries,'buOrderType'),
    botCateTypeCounts:countBy(botEntries,'cateType'),
    botCategoryCount:botCategories.length,
    botReportedCount:botCategories.reduce((n,x)=>n+(Number.isFinite(x.count)?x.count:x.listCount),0),
    botListCount:botCategories.reduce((n,x)=>n+x.listCount,0),
    botPaginationComplete:Array.isArray(bot.detail)&&bot.detail.every(x=>walletCategoryPaginationFailure(x)===null),
    botScopeCategoriesVerified:Array.isArray(bot.detail)&&bot.detail.every(verifiedWalletCategory),
    botUnrecognizedNonemptyCategoryCount:unrecognizedNonemptyCategoryCount(bot.detail),
    botUnverifiedCategoryShape:walletCategoryShape(bot.detail),
    botCategoryDiagnostics:walletCategoryFailureDiagnostics(bot.detail),
    traderCategoryCount:traderCategories.length,
    source:'PIONEX_WALLET_READ_API'
  };
}

function safeReadFailure(reason){
  const message=String(reason?.message||'');
  return message.match(/^pionex_read_(?:api_[A-Z0-9_]{1,48}|http_\d{3}|invalid_json_\d{3})(?=:|$)/)?.[0]
    || (reason?.name==='TimeoutError'?'TIMEOUT':'UNAVAILABLE');
}

export async function fetchPionexReadSnapshot({apiKey,apiSecret,fetchImpl=fetch,now=Date.now,includeStops=false}={}){
  const positionsRequestedAt=now();
  const reads=await Promise.allSettled([
    pionexReadGet('/api/v1/account/balances',{}, {apiKey,apiSecret,fetchImpl,now}),
    pionexReadGet('/uapi/v1/account/balances',{}, {apiKey,apiSecret,fetchImpl,now}),
    pionexReadGet('/uapi/v1/account/positions',{}, {apiKey,apiSecret,fetchImpl,now}),
    pionexReadGet('/api/v1/wallet/balancesFull',{}, {apiKey,apiSecret,fetchImpl,now})
  ]);
  const [spot,fut,positions,full]=reads.map(r=>r.value);
  const walletResult=reads[3].status==='fulfilled'?{ok:true,value:full}:{ok:false,error:safeReadFailure(reads[3].reason)};
  const failed=reads.slice(0,3).find(r=>r.status==='rejected');
  if(failed){
    const failure=new Error(safeReadFailure(failed.reason));
    failure.readStatus=Object.fromEntries(['spot','futures','positions','wallet'].map((name,i)=>
      [name,reads[i].status==='fulfilled'?'OK':safeReadFailure(reads[i].reason)]));
    // Keep an independently timed observation outside the risk and portfolio contracts.
    const total=num(full?.data?.totalInUsdt), stamp=num(full?.timestamp), end=now();
    if(total!==null && total>=0 && Number.isSafeInteger(stamp) && stamp>=positionsRequestedAt-12000 &&
       stamp<=end && end-stamp<900000){
      failure.walletObservation={totalInUsdt:total,observedAt:new Date(stamp).toISOString()};
    }else if(walletResult.ok)failure.readStatus.wallet='UNVERIFIED';
    throw failure;
  }
  const futures=normalizeFuturesBalances(fut?.data||{});
  const rawPositions=positions?.data?.positions;
  const normalizedPositions=normalizeFuturesPositions(positions?.data||{});
  const stopCheck=includeStops&&normalizedPositions.length>0&&Array.isArray(rawPositions)&&rawPositions.length===normalizedPositions.length
    ?readPositionStops(normalizedPositions,positions.timestamp,{apiKey,apiSecret,fetchImpl,now}):null;
  const positionsTimestamp=num(positions?.timestamp) ?? positionsRequestedAt;
  const positionsObservedAt=new Date(positionsTimestamp);

  const wallet=walletResult.ok?normalizeWalletOverview(walletResult.value?.data||{}):null;
  const walletBotProbe=walletResult.ok?await probeWalletBotDetails(wallet?.botEntries||[],{
    apiKey,apiSecret,fetchImpl,now,paginationComplete:wallet.botPaginationComplete,
    categoriesVerified:Array.isArray(walletResult.value?.data?.botAccount?.detail)
      ?wallet.botScopeCategoriesVerified:null,
    unrecognizedNonemptyCategoryCount:wallet.botUnrecognizedNonemptyCategoryCount,
    unverifiedCategoryShape:wallet.botUnverifiedCategoryShape,
    categoryDiagnostics:wallet.botCategoryDiagnostics
  }):null;
  if(walletBotProbe){
    // A request to the grid endpoint can resolve a different product. Require
    // the detail response itself to confirm both the private ID and product.
    const multiDetails=new Map();
    const duplicates=new Set(walletBotProbe.failures.filter(f=>f.reason==='duplicate_id').map(f=>f.buOrderId));
    for(const {wallet:entry,detail} of walletBotProbe.details){
      if(entry.buOrderType==='futures_lite' && detail.buOrderType==='futures_lite' &&
         typeof detail.buOrderId==='string' && detail.buOrderId===entry.buOrderId && !duplicates.has(entry.buOrderId)){
        multiDetails.set(entry.buOrderId,detail);
      }
    }
    if(multiDetails.size)wallet.botEntries=normalizeWalletBotEntries(walletResult.value.data.botAccount.detail,multiDetails);
  }
  const liteSources=walletBotProbe?await supplementLite(wallet,{apiKey,apiSecret,fetchImpl,now}):undefined;
  const spotBalances=normalizeSpotBalances(spot?.data||{});
  // Some Lite accounts return positions:null. Probe trigger availability only,
  // never infer a binding from a wallet bot ID, symbol, count or price.
  const stopReadStatus=includeStops&&liteSources&&!normalizedPositions.length
    ?await readPositionStops([],now(),{apiKey,apiSecret,fetchImpl,now})
    :await stopCheck;
  const at=new Date(now()).toISOString();
  const walletBotRisk=walletBotProbe?buildWalletBotRisk(walletBotProbe,at,wallet?.prices||{}):null;
  return {
    source:'PIONEX_READ_API',
    readOnly:true,
    updatedAt:at,
    snapshotAt:at,
    spotBalances,
    futuresBalances:futures.balances,
    isolatedBalances:futures.isolates,
    futuresPositions:normalizedPositions,
    ...(stopReadStatus?{stopReadStatus}:{}),
    positionsObservedAt:Number.isFinite(positionsObservedAt.getTime()) ? positionsObservedAt.toISOString() : null,
    futuresPositionsComplete:Array.isArray(rawPositions) && rawPositions.length===normalizedPositions.length,
    futuresPositionOmittedCount:Array.isArray(rawPositions) ? rawPositions.length-normalizedPositions.length : null,
    wallet,
    liteSources,
    walletObservedAt:walletResult.ok ? (walletResult.value.timestamp ?? positionsRequestedAt) : null,
    walletBotProbe,
    walletBotRisk,
    walletStatus:walletResult.ok?'OK':'ERROR',
    walletError:walletResult.ok?null:walletResult.error,
    spotBalanceCount:spotBalances.length,
    futuresBalanceCount:futures.balances.length,
    futuresPositionCount:normalizedPositions.length
  };
}

export function readCredentials(env={}){
  const apiKey=String(env.PIONEX_READ_API_KEY||env.PIONEX_API_KEY||'').trim();
  const apiSecret=String(env.PIONEX_READ_API_SECRET||env.PIONEX_API_SECRET||'').trim();
  return {apiKey,apiSecret,ok:!!(apiKey&&apiSecret)};
}

function unavailableLiquidationCheck(checkedAt) {
  return {checkedAt,status:'UNAVAILABLE',thresholdPct:10,coverageComplete:false,
    alerts:[],assessedKeys:[],unknownCount:null,checkedCount:0};
}

export function mergeLiquidationCheck(previous, check, attemptAt) {
  // Two gateway replicas can complete overlapping API reads out of order.
  if (previous && Date.parse(previous.attemptAt) > Date.parse(attemptAt)) return previous;
  const {assessedKeys=[],...report}=check;
  const unresolvedAlerts=[];
  if (!report.coverageComplete && previous) {
    const key=row=>row.kind+':'+row.id;
    const known=new Set([...assessedKeys,...report.alerts.map(key)]);
    const history=[...(previous.alerts||[]),...(previous.unresolvedAlerts||[])];
    for (const row of history) {
      if (known.has(key(row))) continue;
      unresolvedAlerts.push({...row,lastObservedAt:row.lastObservedAt||previous.checkedAt});
      known.add(key(row));
    }
  }
  return {...report,attemptAt,unresolvedAlerts};
}

export function mergePionexAccountState(current,{snapshot=null,liquidationMonitor=null,status,error=null,attemptAt,successAt=null,configured=false}={}){
  const base=current==null?{}:JSON.parse(JSON.stringify(current));
  if(Date.parse(base.pionexAccountSync?.lastAttemptAt)>Date.parse(attemptAt)||
     Date.parse(base.pionexLiquidationMonitor?.attemptAt)>Date.parse(attemptAt))return base;
  if(snapshot){
    syncMultiConfirmations(base,snapshot,liquidationMonitor);
    base.pionexAccount=snapshot;
  }
  if (liquidationMonitor) {
    base.pionexLiquidationMonitor=mergeLiquidationCheck(base.pionexLiquidationMonitor,liquidationMonitor,attemptAt);
  }
  base.pionexAccountSync={
    configured:!!configured,
    readOnly:true,
    endpoints:[
      'GET /api/v1/account/balances',
      'GET /uapi/v1/account/balances',
      'GET /uapi/v1/account/positions',
      'GET /api/v1/wallet/balancesFull'
    ],
    status:String(status||'UNKNOWN'),
    lastAttemptAt:attemptAt||new Date().toISOString(),
    lastSuccessAt:successAt||base?.pionexAccountSync?.lastSuccessAt||null,
    error:error?String(error):null
  };
  base.privateRevision=(Number.isInteger(base.privateRevision)?base.privateRevision:0)+1;
  base.privateUpdatedAt=attemptAt||new Date().toISOString();
  base.privateUpdateSource='automatic_read_only_pionex_account_sync';
  return base;
}

let pool=null,running=false;
function db(env){
  if(!env.DATABASE_URL)return null;
  if(!pool)pool=new Pool({connectionString:env.DATABASE_URL,ssl:{rejectUnauthorized:false}});
  return pool;
}

async function updatePrivateState(env,mutate){
  const p=db(env);if(!p)return false;
  const client=await p.connect();
  try{
    await client.query('BEGIN');
    const r=await client.query('SELECT value FROM meridian_state WHERE key=$1 FOR UPDATE',[PRIVATE_STATE_KEY]);
    const current=r.rows[0]?.value??null;
    if(!current){await client.query('ROLLBACK');return false;}
    const next=mutate(current);
    await client.query('UPDATE meridian_state SET value=$2::jsonb,updated_at=now() WHERE key=$1',[PRIVATE_STATE_KEY,JSON.stringify(next)]);
    await client.query('COMMIT');
    return true;
  }catch(e){
    try{await client.query('ROLLBACK')}catch{}
    throw e;
  }finally{client.release()}
}

export async function runPionexAccountReadOnce({
  includeStops=false,env=process.env,fetchImpl=fetch,now=Date.now,updateState=updatePrivateState,
  notify=async report=>{
    // Native pilot stays isolated from the existing security alert route.
    const [legacy,native]=await Promise.allSettled([
      dispatchLiquidationPush(db(env),report),dispatchNativePush(db(env),report,{env})
    ]);
    if(native.status==='rejected')console.warn('native_push_dispatch_failed');
    if(legacy.status==='rejected')throw legacy.reason;
    return legacy.value;
  }
}={}){
  if(running)return {ok:false,reason:'already_running'};
  running=true;
  const at=new Date(now()).toISOString(),creds=readCredentials(env);
  try{
    if(!env.DATABASE_URL)return {ok:false,reason:'no_database'};
    if(!creds.ok){
      await updateState(env,current=>mergePionexAccountState(current,{
        status:'DISABLED_MISSING_CREDENTIALS',attemptAt:at,configured:false,liquidationMonitor:unavailableLiquidationCheck(at)
      }));
      return {ok:false,reason:'missing_credentials'};
    }
    const snapshot=await fetchPionexReadSnapshot({apiKey:creds.apiKey,apiSecret:creds.apiSecret,fetchImpl,now,includeStops});
    let liquidationMonitor,referenceMarks;
    try {
      liquidationMonitor=await assessPionexLiquidation(snapshot,{fetchImpl,now,onMarks:marks=>{referenceMarks=marks;}});
    } catch {
      // A failure in the risk check must not suppress the successful portfolio refresh.
      liquidationMonitor=unavailableLiquidationCheck(new Date(now()).toISOString());
    }
    let committedMonitor;
    const applied=await updateState(env,current=>{
      const next=mergePionexAccountState(current,{
        snapshot,liquidationMonitor,status:'OK',attemptAt:at,successAt:at,configured:true
      });
      if (next.pionexLiquidationMonitor?.attemptAt===at){
        committedMonitor=next.pionexLiquidationMonitor;
        if(liquidationMonitor.status!=='UNAVAILABLE'){
          const references=compareMultiReferences(snapshot,liquidationMonitor,referenceMarks);
          committedMonitor.references=references;
          liquidationMonitor.references=references;
        }
      }
      return next;
    });
    let pushStatus=null,acceptedPushMessages=null,compactPushMessages=null;
    if (applied && committedMonitor) {
      try {
        const result=await notify(liquidationMonitor);
        if(Number.isSafeInteger(result?.registered)){
          pushStatus=result.registered;
          acceptedPushMessages=result.accepted??0;
          compactPushMessages=result.compact??0;
        }

      } catch(error) {
        const batch=error?.message==='push_delivery_incomplete' && Array.isArray(error.failures);
        if(batch){
          pushStatus=error.registered;
          acceptedPushMessages=error.accepted;
          compactPushMessages=error.compact;
        }
        console.warn('[PIONEX_LIQUIDATION] delivery unavailable',batch?error.failures.join(','):pushFailure(error));
      }
    }
    const strictLiveReady=applied&&snapshot?.walletBotRisk?.detailsComplete===true;
    const mirrorDispatch=strictLiveReady
      ? await dispatchAssetWatchMirror({env,fetchImpl,now})
      : {ok:false,reason:'strict_live_not_ready',configured:!!String(env.MERIDIAN_GITHUB_ASSET_WATCH_TOKEN||'').trim(),dispatched:false};
    return {
      ok:applied,
      mirrorDispatch:{ok:mirrorDispatch.ok,configured:mirrorDispatch.configured===true,dispatched:mirrorDispatch.dispatched===true,reason:mirrorDispatch.reason||null},
      spotBalanceCount:snapshot.spotBalanceCount,
      futuresBalanceCount:snapshot.futuresBalanceCount,
      futuresPositionCount:snapshot.futuresPositionCount,
      walletStatus:snapshot.walletStatus,
      walletBotCategoryCount:snapshot.wallet?.botCategoryCount??0,
      walletBotReportedCount:snapshot.wallet?.botReportedCount??0,
      walletBotListCount:snapshot.wallet?.botListCount??0,
      liteTracking:committedMonitor?.liteTracking??null,
      walletBotCandidateCount:snapshot.walletBotProbe?.candidateCount??0,
      walletBotDetailSuccessCount:snapshot.walletBotProbe?.successCount??0,
      walletBotDetailFailureCount:snapshot.walletBotProbe?.failureCount??0,
      registeredPushDevices:pushStatus,acceptedPushMessages,compactPushMessages,
      liteSources:snapshot.liteSources,
      ...(snapshot.stopReadStatus?{stopReadStatus:snapshot.stopReadStatus}:{}),
      liquidationCoverage:applied && committedMonitor && {
        checkedAt:committedMonitor.checkedAt,complete:committedMonitor.coverageComplete,
        checked:committedMonitor.checkedCount,unknown:committedMonitor.unknownCount,
        reasons:committedMonitor.unknownReasons,lite:committedMonitor.liteCoverage
      },
      walletBotRiskRows:snapshot.walletBotRisk?.botCount??0,
      walletBotRiskSupportedRows:snapshot.walletBotRisk?.supportedRows??0,
      walletBotRiskRejectedCount:snapshot.walletBotRisk?.rejectedCount??0,
      walletBotRiskTypePassCount:snapshot.walletBotRisk?.typePassCount??0,
      walletBotRiskStatusPassCount:snapshot.walletBotRisk?.statusPassCount??0,
      walletBotRiskSymbolPassCount:snapshot.walletBotRisk?.symbolPassCount??0,
      walletBotRiskSidePassCount:snapshot.walletBotRisk?.sidePassCount??0,
      walletBotRiskComplete:snapshot.walletBotRisk?.detailsComplete===true
    };
  }catch(e){
    const msg=String(e?.message||e);
    try{
      if(env.DATABASE_URL){
        const failure=unavailableLiquidationCheck(at);
        let committed=false;
        const saved=await updateState(env,current=>{
          const next=mergePionexAccountState(current,{
            status:'ERROR',error:msg,attemptAt:at,configured:creds.ok,liquidationMonitor:failure
          });
          committed=next.pionexLiquidationMonitor?.attemptAt===at;
          if(committed && e?.readStatus){
            next.pionexAccountSync.readStatus=e.readStatus;
            if(e.walletObservation)next.pionexAccountSync.walletObservation=e.walletObservation;
          }
          return next;
        });
        if(saved&&committed)await notify(failure);
      }
    }catch{}
    return {ok:false,reason:msg,...(e?.readStatus?{readStatus:e.readStatus}:{})};
  }finally{running=false}
}

export function startPionexAccountReadSync({env=process.env,fetchImpl=fetch}={}){
  const configuredMinutes=Number(env.MERIDIAN_PIONEX_READ_SYNC_MINUTES||5);
  const mins=Number.isFinite(configuredMinutes) ? Math.min(30,Math.max(5,configuredMinutes)) : 5;
  const creds=readCredentials(env);
  if(!env.DATABASE_URL){
    console.log('[PIONEX_ACCOUNT_READ] disabled · missing database');
    return {enabled:false,reason:'no_database'};
  }
  const tick=async()=>{
    const r=await runPionexAccountReadOnce({env,fetchImpl,includeStops:env.PIONEX_READ_STOPS!=='0'});
    console.log('[PIONEX_ACCOUNT_READ]',r.ok?'ok':'not-ready',r);
  };
  setTimeout(tick,9000);
  if(!creds.ok){
    console.log('[PIONEX_ACCOUNT_READ] waiting for read-only credentials · diagnostic will be published once');
    return {enabled:false,configured:false,intervalMin:mins,readOnly:true,reason:'missing_credentials'};
  }
  const timer=setInterval(tick,mins*60000);timer.unref?.();
  console.log('[PIONEX_ACCOUNT_READ] enabled · every '+mins+' min');
  return {enabled:true,configured:true,intervalMin:mins,readOnly:true};
}


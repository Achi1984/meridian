import {buildPionexDepotModel} from './v11/depot-current-model.js';
import {buildLedgerManualModel} from './v11/ledger-manual-model.js';

const interval = 300000;
const causeCodes = new Set([
  'SOURCE_UNAVAILABLE','MARKET_DATA_UNAVAILABLE','PIONEX_INCOMPLETE',
  'LEDGER_INCOMPLETE','LEDGER_PRICE_INCOMPLETE','OKX_INCOMPLETE',
  'FX_INVALID','FX_STALE','VALUATION_INCOMPLETE'
]);
async function market(url) {
  const response = await fetch(url, {signal: AbortSignal.timeout(8000), redirect:'error'});
  if (!response.ok) throw Error('quote unavailable');
  return response.json();
}

export function okxValue(data, now) {
  const rows = (data?.portfolio?.manualVenueBalances || []).filter(row =>
    String(row.venue ?? row.name).trim().toUpperCase() === 'OKX' &&
    ['OKX_READ_API_ASSET_VALUATION','USER_CONFIRMED_PORTFOLIO_AUTHORITY'].includes(row.source));
  if (rows.length !== 1) return null;
  const row = rows[0], rawTime = row.updatedAt ?? row.snapshotAt ?? row.asOf;
  const at = typeof rawTime === 'number' ? rawTime : Date.parse(rawTime);
  const raw = row.valueUsd ?? row.totalUsd ?? row.equityUsd ?? (row.currency === 'USD' ? row.value : null);
  if (!(typeof raw === 'number' || typeof raw === 'string' && /^\d+(\.\d+)?$/.test(raw))) return null;
  const value = Number(raw);
  return Number.isFinite(value) && value >= 0 && at <= now && now-at <= 86400000 ? {value,at} : null;
}

function commandEvaluation(data,tickers,fx,now) {
  const p = buildPionexDepotModel({private:true,data},{now});
  const l = buildLedgerManualModel(data?.portfolio?.ledgerManualSnapshot,{tickers,pricesAt:now,now});
  const o = okxValue(data,now), rate = Number(fx?.price), at = Date.parse(fx?.time);
  const causes = [];
  if (p.status !== 'FRESH_SNAPSHOT' || !['USD','USDT'].includes(p.valuationCurrency)) causes.push('PIONEX_INCOMPLETE');
  if (!l) causes.push('LEDGER_INCOMPLETE');
  else if (!Number.isFinite(l.total)) causes.push('LEDGER_PRICE_INCOMPLETE');
  if (!o) causes.push('OKX_INCOMPLETE');
  if (!Number.isFinite(rate) || rate <= 0 || !Number.isFinite(at) || at > now) causes.push('FX_INVALID');
  else if (now-at >= 180000) causes.push('FX_STALE');
  if (causes.length) return {sample:null,causes};
  const total = (p.valuationCurrency === 'USD' ? p.totalUsd : p.totalUsd*rate) + l.total*rate + o.value;
  return Number.isFinite(total) ? {sample:{total,pionex:p.totalUsd,pionexCurrency:p.valuationCurrency,
    pionexAt:p.sourceAt,ledger:l.total,ledgerQuantitiesAt:l.observedAt,okx:o.value,okxAt:o.at,rate,rateAt:at},causes:[]} :
    {sample:null,causes:['VALUATION_INCOMPLETE']};
}

export function commandObservation(data,tickers,fx,now) {
  return commandEvaluation(data,tickers,fx,now).sample;
}

export function commandHistory(db,load) {
  let ready, busy = false, completedSlot = null, prunedSlot = null;
  function schema() {
    return ready ??= db.query('CREATE TABLE IF NOT EXISTS meridian_command_history (slot bigint PRIMARY KEY, at_ms bigint NOT NULL, sample jsonb)').catch(e=>{ready=null;throw e;});
  }
  async function capture() {
    if (busy || completedSlot === Math.floor(Date.now()/interval)) return;
    busy=true;
    try {
      await schema();
      let evaluation;
      let data;
      try { data=await load(); }
      catch { evaluation={sample:null,causes:['SOURCE_UNAVAILABLE']}; }
      if (!evaluation) {
        let tickers,fx;
        try {
          const ledgerWithoutPrices = buildLedgerManualModel(data?.portfolio?.ledgerManualSnapshot, {now:Date.now()});
          const tickerRequest = Number.isFinite(ledgerWithoutPrices?.total)
            ? undefined
            : market('https://data-api.binance.vision/api/v3/ticker/price');
          [tickers,fx]=await Promise.all([tickerRequest,market('https://api.exchange.coinbase.com/products/USDT-USD/ticker')]);
        } catch { evaluation={sample:null,causes:['MARKET_DATA_UNAVAILABLE']}; }
        if (!evaluation) {
          try { evaluation=commandEvaluation(data,tickers,fx,Date.now()); }
          catch { evaluation={sample:null,causes:['VALUATION_INCOMPLETE']}; }
        }
      }
      const at=Date.now();
      const slot=Math.floor(at/interval);
      const sample=evaluation.sample||{causes:evaluation.causes};
      await db.query("INSERT INTO meridian_command_history VALUES ($1,$2,$3::jsonb) ON CONFLICT (slot) DO UPDATE SET at_ms=EXCLUDED.at_ms,sample=EXCLUDED.sample WHERE COALESCE(meridian_command_history.sample->>'total','')='' AND (EXCLUDED.sample->>'total' IS NOT NULL OR meridian_command_history.at_ms<=EXCLUDED.at_ms)",
        [slot,at,JSON.stringify(sample)]);
      if (evaluation.sample) completedSlot=slot;
      if (prunedSlot !== slot) {
        await db.query('DELETE FROM meridian_command_history WHERE at_ms < $1',[at-32*86400000]);
        prunedSlot=slot;
      }
    } catch { console.warn('[COMMAND_HISTORY] capture unavailable'); }
    finally {busy=false;}
  }
  return {capture, async read() {
    await schema();
    const rows=await db.query("SELECT at_ms,sample->>'total' AS total,sample->'causes' AS causes FROM meridian_command_history WHERE at_ms >= $1 ORDER BY slot",[Date.now()-31*86400000]);
    return {private:true,points:rows.rows.map(r=>{
      const causes=Array.isArray(r.causes)?[...new Set(r.causes.filter(code=>causeCodes.has(code)))]:[];
      return [Number(r.at_ms),r.total===null?null:Number(r.total),causes.length?causes:null];
    })};
  }};
}


import {buildPionexDepotModel} from './v11/depot-current-model.js';
import {buildLedgerManualModel} from './v11/ledger-manual-model.js';

const interval = 300000;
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

export function commandObservation(data,tickers,fx,now) {
  const p = buildPionexDepotModel({private:true,data},{now});
  const l = buildLedgerManualModel(data?.portfolio?.ledgerManualSnapshot,{tickers,pricesAt:now,now});
  const o = okxValue(data,now), rate = Number(fx?.price), at = Date.parse(fx?.time);
  if (p.status !== 'FRESH_SNAPSHOT' || !['USD','USDT'].includes(p.valuationCurrency) ||
      !Number.isFinite(l?.total) || !o || !Number.isFinite(rate) || rate <= 0 ||
      !Number.isFinite(at) || at > now || now-at >= 180000) return null;
  const total = (p.valuationCurrency === 'USD' ? p.totalUsd : p.totalUsd*rate) + l.total*rate + o.value;
  return Number.isFinite(total) ? {total,pionex:p.totalUsd,pionexCurrency:p.valuationCurrency,
    pionexAt:p.sourceAt,ledger:l.total,ledgerQuantitiesAt:l.observedAt,okx:o.value,okxAt:o.at,rate,rateAt:at} : null;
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
      const data=await load();
      let sample=null;
      try {
        const [tickers,fx]=await Promise.all([market('https://data-api.binance.vision/api/v3/ticker/price'),market('https://api.exchange.coinbase.com/products/USDT-USD/ticker')]);
        sample=commandObservation(data,tickers,fx,Date.now());
      } catch { /* Record the missed observation. */ }
      const at=Date.now();
      const slot=Math.floor(at/interval);
      await db.query('INSERT INTO meridian_command_history VALUES ($1,$2,$3::jsonb) ON CONFLICT (slot) DO UPDATE SET at_ms=EXCLUDED.at_ms,sample=EXCLUDED.sample WHERE meridian_command_history.sample IS NULL AND EXCLUDED.sample IS NOT NULL',
        [slot,at,sample?JSON.stringify(sample):null]);
      if (sample) completedSlot=slot;
      if (prunedSlot !== slot) {
        await db.query('DELETE FROM meridian_command_history WHERE at_ms < $1',[at-32*86400000]);
        prunedSlot=slot;
      }
    } catch { console.warn('[COMMAND_HISTORY] capture unavailable'); }
    finally {busy=false;}
  }
  return {capture, async read() {
    await schema();
    const rows=await db.query("SELECT at_ms,sample->>'total' AS total FROM meridian_command_history WHERE at_ms >= $1 ORDER BY slot",[Date.now()-31*86400000]);
    return {private:true,points:rows.rows.map(r=>[Number(r.at_ms),r.total===null?null:Number(r.total)])};
  }};
}

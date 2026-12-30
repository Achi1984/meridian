// Display only. Never promote manual quantities to verified balances or use these marks for returns.
import {validateLedgerManualSnapshot} from './ledger-manual-snapshot.js';

const minute=60000, day=1440*minute;
const number=x=>typeof x==='number'?x:typeof x==='string'&&/^(0|[1-9]\d*)(\.\d+)?$/.test(x)?Number(x):NaN;
function time(x){
  if(typeof x==='string'&&/^(?:\d{10}|\d{13})$/.test(x))x=Number(x);
  if(typeof x==='number')return x<1e11?x*1000:x;
  return typeof x==='string'&&/^\d{4}-\d\d-\d\dT/.test(x)?Date.parse(x):NaN;
}
const fresh=(t,at,ttl)=>Number.isSafeInteger(t)&&t>0&&t<=at&&at-t<ttl;
const amount=x=>Number.isFinite(x)&&x>=0;
function valid(p){
  return Number.isSafeInteger(p?.at)&&p.at>0&&fresh(p.fxAt,p.at,3*minute)&&
    fresh(p.walletAt,p.at,15*minute)&&fresh(p.okxAt,p.at,day)&&fresh(p.ledgerAt,p.at,Infinity)&&
    [p.ledger,p.okx,p.pionex,p.ledger+p.okx+p.pionex].every(amount);
}
export function wealthMark(data,prices,fx,at){
  const portfolio=data?.portfolio,w=data?.pionexAccount;
  const manual=validateLedgerManualSnapshot(portfolio?.ledgerManualSnapshot,{now:at});
  if(!manual||w?.walletStatus!=='OK'||data.pionexAccountSync?.status!=='OK'||
     !Array.isArray(portfolio.manualVenueBalances)||!Number.isFinite(fx?.rate)||fx.rate<=0)return null;
  const rows=portfolio.manualVenueBalances.filter(x=>String(x?.venue??x?.name).trim().toUpperCase()==='OKX');
  if(rows.length!==1||!['OKX_READ_API_ASSET_VALUATION','USER_CONFIRMED_PORTFOLIO_AUTHORITY'].includes(rows[0].source))return null;
  const o=rows[0];
  let ledger=0;
  for(const {symbol,quantity} of manual.holdings){
    if(Number(quantity)===0)continue;
    const price=symbol==='USDT'?1:prices?.[symbol];
    if(!Number.isFinite(price)||price<=0)return null;
    ledger+=Number(quantity)*price*fx.rate;
  }
  const p={at,ledger,ledgerAt:time(manual.observedAt),fxAt:fx.at,
    walletAt:time(w.walletObservedAt??w.updatedAt??w.snapshotAt),pionex:number(w.wallet?.totalInUsdt)*fx.rate,
    okxAt:time(o.updatedAt??o.snapshotAt??o.asOf),
    okx:number(o.valueUsd??o.totalUsd??o.equityUsd??(o.currency==='USD'?o.value:null))};
  return valid(p)?p:null;
}
async function dollar(get,clock){
  try{
    const q=await get('https://api.exchange.coinbase.com/products/USDT-USD/ticker');
    const rate=number(q?.price),at=time(q?.time);
    if(Number.isFinite(rate)&&rate>0&&fresh(at,clock(),3*minute))return {rate,at};
  }catch{}
  const r=await get('https://api.kraken.com/0/public/Trades?pair=USDTUSD&count=1');
  if(r?.error?.length!==0)return null;
  const row=(r.result?.USDTZUSD??r.result?.USDTUSD)?.at(-1);
  return {rate:number(row?.[0]),at:Math.floor(number(row?.[2])*1000)};
}
export async function recordWealth(db,data,prices,get,clock){
  if(!data?.portfolio?.ledgerManualSnapshot)return 'NO_MANUAL';
  const fx=await dollar(get,clock),at=clock();
  const point=wealthMark(data,prices,fx,at);
  if(!point)return 'INCOMPLETE';
  await db.query('CREATE TABLE IF NOT EXISTS meridian_wealth_usd_v1 (bucket bigint PRIMARY KEY, mark jsonb NOT NULL)');
  const bucket=Math.floor(at/(5*minute));
  await db.query('INSERT INTO meridian_wealth_usd_v1(bucket,mark) VALUES ($1,$2::jsonb) ON CONFLICT (bucket) DO NOTHING',[bucket,JSON.stringify(point)]);
  await db.query('DELETE FROM meridian_wealth_usd_v1 WHERE bucket < $1',[bucket-31*288]);
  return 'OK';
}
export async function readWealth(db,rangeMs,now=Date.now()){
  // Bound a 30-day response while preserving actual timestamps and the last observation.
  const width=rangeMs>7*day?4:1;
  const start=Math.floor((now-rangeMs)/(5*minute)),end=Math.floor(now/(5*minute));
  const {rows}=await db.query(`SELECT DISTINCT ON (bucket / $3::bigint) mark
    FROM meridian_wealth_usd_v1 WHERE bucket BETWEEN $1 AND $2
    ORDER BY bucket / $3::bigint, bucket DESC`,[start,end,width]);
  const points=rows.map(r=>r.mark).filter(p=>valid(p)&&p.at>=now-rangeMs&&p.at<=now);
  return {version:'WEALTH_USD_V1',source:'POSTGRES_MANUAL_LEDGER_MARKS',points};
}

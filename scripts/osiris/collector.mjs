import {createRequire} from 'node:module'
import {pathToFileURL} from 'node:url'
import {setTimeout as sleep} from 'node:timers/promises'

export const pairs = 'BTC ETH SOL XRP DOGE ADA AVAX LINK SUI APT NEAR INJ OP ARB WLD LTC BCH DOT UNI AAVE ATOM FIL TRX TON BNB HBAR ETC RENDER ICP POL'.split(' ').map(x=>x+'USDT')
export const period=1200000, end=Date.UTC(2027,0,1)
export function classify(data,at) {
  function read(g,k,min=-Infinity,max=Infinity) {
    const t=data?.[g]?.timestamp, x=data?.[g]?.[k]
    return Number.isSafeInteger(t)&&Number.isFinite(x)&&at>=t&&at-t<=90000&&x>=min&&x<=max ? x:null
  }
  const score=read('volsurge','SCORE',0), flow=read('trades','FLOW',-1,1)
  const move=read('movers','PCT_5M',-100), shorts=read('liquidations','SHORT_5M',0)
  return {score,flow,move,shorts,
    OS01:[score,flow].includes(null)?null:score>=1&&flow>0,
    OS02:[flow,move,shorts].includes(null)?null:flow>0&&move>0&&shorts>0}
}
export function batch(b,at) {
  if(!Number.isSafeInteger(at)||at>=end||b?.exchange!=='binance'||b.interval!=='5m'||!b.data?.BTCUSDT) throw Error('schema/time')
  return pairs.map(symbol=>({symbol,at,...classify(b.data[symbol],at)}))
}
export function allowed(now,last) {
  return now>=Date.UTC(2026,11,26)&&now+15000<end&&now-last>=period
}
async function collect(){
  const key=process.env.OSIRIS_API_KEY
  if(!key?.startsWith('osk_')||!process.env.DATABASE_URL) throw Error('config')
  const {Client}=createRequire(process.cwd()+'/package.json')('pg')
  const db=new Client({connectionString:process.env.DATABASE_URL,connectionTimeoutMillis:6000,statement_timeout:5000})
  await db.connect()
  const q=(...args)=>db.query(...args)
  try {
    if(!(await q('select pg_try_advisory_lock(25420001) as ok')).rows[0].ok) return
    await q('create table if not exists meridian_osiris_v1 (started bigint primary key, status int not null, samples jsonb)')
    while(Date.now()+15000<end){
      const last=(await q('select started,status from meridian_osiris_v1 order by started desc limit 1')).rows[0]
      if([401,403,429].includes(last?.status)) break
      const start=Date.now()
      if(!allowed(start,Number(last?.started||0))){
        await sleep(60000)
        continue
      }
      await q('insert into meridian_osiris_v1(started,status) values($1,0)',[start])
      let status=-1, rows=[]
      try{
        const r=await fetch('https://osiristrader.com/api/v1/metrics?symbols='+pairs.join(',')+'&interval=5m',
          {headers:{Authorization:'Bearer '+key},redirect:'error',signal:AbortSignal.timeout(10000)})
        status=r.status
        if(r.ok){
          const b=await r.json()
          rows=batch(b,Date.now())
        }
      }catch{if(status===200)status=-2}
      await q('update meridian_osiris_v1 set status=$1,samples=$2 where started=$3',[status,JSON.stringify(rows),start])
      console.log(new Date().toISOString(),status,rows.length,...['OS01','OS02'].map(k=>rows.filter(x=>x[k]!==null).length))
      if([401,403,429].includes(status))break
      await sleep(period)
    }
  }finally{await db.end()}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
  collect().catch(e=>{console.error('collector stopped',String(e.code||'config').replace(/[^A-Z0-9_]/g,'').slice(0,20));process.exitCode=1})

/** Read-only Osiris bridge, no database writes, network fetch or collector launch.
 * Uses the import-only exports of scripts/osiris/collector.mjs, #2541.
 * Optional input is a locally authorized JSONL export of the existing samples.
 */
import {readFileSync} from "node:fs"
import {pathToFileURL} from "node:url"
import assert from "node:assert/strict"
function check(){
 if(Number(new Intl.DateTimeFormat("en",{timeZone:"Europe/Vienna",year:"numeric"}).format(Date.now()))>=2027)throw Error('closed')
}
check()
const {pairs,allowed,classify}=await import(pathToFileURL(process.argv[2]))
check()
const lines=readFileSync("decisions.csv","utf8").trim().split("\n").slice(1)
const times=new Set(lines.map(l=>Date.parse(l.split(',')[0]+"T00:00:00Z")-86400000))
const start=Date.UTC(2026,11,26)
assert.equal(pairs.length,30)
assert.equal(allowed(start,0),true)
assert.equal(allowed(start-1,0),false)
const valid=[...times].filter(t=>allowed(t,0))
assert.equal(valid.length,0)
const empty=classify({},start)
assert.equal(empty.OS01,null)
assert.equal(empty.OS02,null)
const result={universe:pairs.length,cutoffs:times.size,latest:new Date(Math.max(...times)).toISOString(),
 earliestAllowed:new Date(start).toISOString(),eligible:valid.length,matched:0,source:'collector_time_gate'}
if(process.argv[3]){
 check()
 // Pre-filter authorized export to 2026 externally. No later input permitted.
 const rows=readFileSync(process.argv[3],"utf8").trim().split("\n").filter(Boolean).map(JSON.parse)
 for(const row of rows){
  check()
  if(!Number.isSafeInteger(row.started)||row.started<start||row.started>=Date.UTC(2026,11,31,23))throw Error('outside permitted period')
  if(row.status!==200)continue
  for(const z of row.samples){
   if(!pairs.includes(z.symbol)||!Number.isSafeInteger(z.at)||z.at<row.started||z.at>=Date.UTC(2026,11,31,23))throw Error('bad snapshot')
   if([...times].some(t=>t>=z.at&&t-z.at<=90000)&&(z.OS01!=null||z.OS02!=null))result.matched++
  }
 }
 result.source='export'
}
console.log(JSON.stringify(result))

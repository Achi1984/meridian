import {allocate,portfolioHealthy} from './portfolio.mjs'
import {journals} from './journals.mjs'
import {attach} from './adaptive.mjs'
import {readFileSync,writeFileSync} from 'node:fs'
import {phaseAt,decode,observe} from './engine.mjs'
import {metrics} from './metrics.mjs'

const read=file=>JSON.parse(readFileSync(file,'utf8'))
function optional(file){try{return read(file)}catch{return null}}
const log=read('previous.json')
const btc=optional('btc-compound-paper.json')
const wld=optional('wld-breakout-forward.json')
const barometer=optional('barometer.json')
const now=Date.now()
let study=null, phase='unknown', risk=null
try {study=decode(btc,now)}catch{}
try {phase=phaseAt(barometer,now)}catch{}
try {if(study&&now-study.through<10800000)risk=metrics(btc,wld,now)}catch{}
const snapshot=observe(study,phase,log,now)
snapshot.report.metrics=risk
try { attach(snapshot,study,barometer?.day) } catch {
  delete snapshot.report.adaptive
  delete snapshot.log.at(-1).weight
  delete snapshot.log.at(-1).day
  console.error("Adaptive comparison unavailable")
}
// Fail closed independently. Keep the existing BTC-only report available.
const latest=snapshot.log.at(-1)
latest.portfolio=null
snapshot.report.portfolio=null
try {
  snapshot.report.portfolio=allocate(snapshot,journals(btc,wld,study,now))
  if(!portfolioHealthy(snapshot.report,snapshot.log,now))throw Error('Portfolio check failed')
} catch {
  latest.portfolio=null
  snapshot.report.portfolio=null
  console.error('Portfolio simulation unavailable')
}
writeFileSync('report.json',JSON.stringify(snapshot.report)+'\n')
writeFileSync('decisions.json',JSON.stringify(snapshot.log)+'\n')
console.log('Public observation:',snapshot.report.choice,snapshot.report.reason,'pairs:',snapshot.report.pairs)

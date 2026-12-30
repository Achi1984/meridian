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
writeFileSync('report.json',JSON.stringify(snapshot.report)+'\n')
writeFileSync('decisions.json',JSON.stringify(snapshot.log)+'\n')
console.log('Public observation:',snapshot.report.choice,snapshot.report.reason,'pairs:',snapshot.report.pairs)

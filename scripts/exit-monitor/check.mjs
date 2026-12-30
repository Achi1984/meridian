import {portfolioHealthy} from './portfolio.mjs'
import {readFileSync} from 'node:fs'
import {healthy} from './adaptive.mjs'
const read=name=>JSON.parse(readFileSync('feed/'+name+'.json','utf8'))
const report=read('report'),log=read('decisions'),now=Date.now()
if(!healthy(report,log,now)||!portfolioHealthy(report,log,now))throw Error('Missing, stale or inconsistent paper observation')
console.log('Public simulation and decision ledger are current.')

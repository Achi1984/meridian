import {readFileSync} from 'node:fs'
import {healthy} from './adaptive.mjs'
const read=name=>JSON.parse(readFileSync('feed/'+name+'.json','utf8'))
if(!healthy(read('report'),read('decisions'),Date.now()))throw Error('Missing, stale or inconsistent paper observation')
console.log('Public simulation and decision ledger are current.')

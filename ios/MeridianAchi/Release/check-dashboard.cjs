const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const context = vm.createContext({})
vm.runInContext(fs.readFileSync(__dirname+'/../Sources/Catalog.js','utf8'),context)
const at = 1767225600000
function project(rows, stamp=at) {
  return JSON.parse(context.decodeReport('research',JSON.stringify({as_of:stamp,research:{as_of:stamp,rows}}))).rows
}
const base={phase:'stress',variant:'LS01',net:0,trades:0,drawdown:0.03,ex_best:-2}
const rows=project([base,{...base,phase:'forward',variant:'LS010'},{...base,phase:'holdout',net:null,ex_best:null,drawdown:null},{...base,phase:'train'}])
assert.deepEqual(rows.map(x=>x.id),['stress:LS01','forward:LS010','holdout:LS01'])
assert.equal(rows[0].net,0)
assert.equal(rows[0].closed,0)
assert.equal(rows[0].maxDD,3)
assert.equal(rows[0].withoutBest,-2)
assert.equal(rows[2].net,null)
assert.equal(rows[2].maxDD,null)
assert.equal(rows[2].withoutBest,null)
assert.equal(project([{...base,drawdown:-1}])[0].maxDD,null)
assert.equal(project([{...base,trades:-1}])[0].closed,null)
assert.equal(project([{...base,trades:0.5}])[0].closed,null)
assert.throws(()=>project([base,base]))
assert.throws(()=>project([{...base,variant:'  '}]))
assert.throws(()=>project([base],1798761600000))
console.log('14 native dashboard assertions passed')

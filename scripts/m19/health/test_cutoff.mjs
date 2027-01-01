import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
const {end, allowed, batch}=await import(pathToFileURL(process.argv[2]))
const limit=Date.parse('2027-01-01T00:00:00+01:00')
assert.equal(end,limit)
assert.equal(allowed(limit-15001,0),true)
assert.equal(allowed(limit-15000,0),false)
assert.equal(allowed(limit,0),false)
const payload={exchange:'binance', interval:'5m', data:{BTCUSDT:{}}}
assert.equal(batch(payload,limit-1).length,30)
assert.throws(()=>batch(payload,limit),/schema\/time/)

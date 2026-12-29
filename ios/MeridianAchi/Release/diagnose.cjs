// Run only from a reviewed checkout with a private read token in the environment.
// No CLI secrets, redirects, file output, remote code or unfiltered diagnostics.
const fs = require('node:fs')
const vm = require('node:vm')
const context = vm.createContext({})
vm.runInContext(fs.readFileSync(__dirname + '/../Sources/Catalog.js','utf8'), context)
const endpoint = 'https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/dashboard'
function project(raw) {
  const d = JSON.parse(context.depotProjection(raw,'','','','',String(Date.now()),''))
  const age = t => Number.isSafeInteger(t) && t > 0 && t <= Date.now() ? Math.floor((Date.now()-t)/60000) : null
  return {source:d.healthCode, attemptMinutes:age(d.attemptAt), successMinutes:age(d.syncAt),
    coverage:d.risk?.full === true ? 'FULL' : d.risk ? 'PARTIAL' : 'UNKNOWN'}
}
async function inspect(token, get=fetch) {
  if (!token || token.length>4096 || /[\s\x00-\x1f]|:\/\//.test(token)) return {error:'ACCESS_REQUIRED'}
  try {
    const response = await get(endpoint,{method:'GET',redirect:'error',cache:'no-store',
      headers:{Accept:'application/json', Authorization:'Bearer '+token},signal:AbortSignal.timeout(14000)})
    if ([401,403].includes(response.status)) return {error:'ACCESS_DENIED'}
    if (response.status!==200) return {error:'GATEWAY'}
    const chunks=[]
    let size=0
    for await(const part of response.body) {
      size+=part.byteLength
      if(size>2097152) return {error:'TOO_LARGE'}
      chunks.push(part)
    }
    try { return project(Buffer.concat(chunks).toString('utf8')) }
    catch { return {error:'INVALID_RESPONSE'} }
  } catch { return {error:'UNREACHABLE'} }
}
module.exports={inspect,project}
if(require.main===module) inspect(process.env.MERIDIAN_DIAGNOSTIC_READ_TOKEN).then(report=>{
  console.log(JSON.stringify(report))
  if(report.error) process.exitCode=2
})
